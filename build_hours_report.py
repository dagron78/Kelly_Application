#!/usr/bin/env python3
"""
build_hours_report.py

Combine ADP and Paycom hour exports into a structured report and compute FTEs.
Optionally compare against an official summary.

Usage:
  python build_hours_report.py \
      --adp "/path/to/vance adp.xlsx" \
      --paycom "/path/to/vance paycom.xlsx" \
      --out "/path/to/Vance_Hours_FTE_Report.xlsx" \
      [--official "/path/to/Vance 2024-2025 Payroll Hours 8-1-24 to 8-1-25.xlsx"] \
      [--fte-denominator 2080]

Requires: pandas, numpy, xlsxwriter
"""

import argparse
import re
import sys
from pathlib import Path
from datetime import datetime
import numpy as np
import pandas as pd


# =============================================================================
# Custom Exceptions
# =============================================================================

class PayrollReportError(Exception):
    """Base exception for payroll report errors."""
    pass


class FileValidationError(PayrollReportError):
    """Raised when input file validation fails."""
    pass


class DataProcessingError(PayrollReportError):
    """Raised when data processing fails."""
    pass


class ColumnMappingError(PayrollReportError):
    """Raised when expected columns are missing."""
    pass


# =============================================================================
# Validation Functions
# =============================================================================

def validate_excel_file(path: Path, file_type: str = "input") -> tuple[bool, list[str]]:
    """
    Validate that an Excel file exists, is readable, and has data.
    
    Args:
        path: Path to the Excel file
        file_type: Description for error messages ("ADP", "Paycom", etc.)
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    
    if not path.exists():
        errors.append(f"{file_type} file not found: {path}")
        return False, errors
    
    if path.suffix.lower() not in ['.xlsx', '.xls']:
        errors.append(f"{file_type} file must be an Excel file (.xlsx or .xls), got: {path.suffix}")
        return False, errors
    
    try:
        # Try to read first few rows to validate structure
        df = pd.read_excel(path, nrows=5)
        if df.empty:
            errors.append(f"{file_type} file appears to be empty")
            return False, errors
    except PermissionError:
        errors.append(f"Permission denied reading {file_type} file. Is it open in Excel?")
        return False, errors
    except Exception as e:
        errors.append(f"Error reading {file_type} file: {str(e)}")
        return False, errors
    
    return True, errors


def validate_adp_columns(path: Path) -> tuple[bool, list[str]]:
    """
    Validate ADP file has required columns.
    
    Args:
        path: Path to the ADP Excel file
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    required = {"Job title", "Shift", "Unnamed: 1", "Unnamed: 12"}
    
    try:
        df = pd.read_excel(path, nrows=1)
        missing = required - set(df.columns)
        if missing:
            errors.append(f"ADP file missing required columns: {missing}")
            errors.append(f"Found columns: {list(df.columns)[:10]}...")
    except Exception as e:
        errors.append(f"Error reading ADP file for validation: {str(e)}")
    
    return len(errors) == 0, errors


def validate_paycom_columns(path: Path) -> tuple[bool, list[str]]:
    """
    Validate Paycom file has required columns.
    
    Args:
        path: Path to the Paycom Excel file
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    required = {"Job Titles Desc", "Shift Desc", "Typedesc", "Hours/Units", "Register Type"}
    
    try:
        df = pd.read_excel(path, nrows=1)
        missing = required - set(df.columns)
        if missing:
            errors.append(f"Paycom file missing required columns: {missing}")
            errors.append(f"Found columns: {list(df.columns)[:10]}...")
    except Exception as e:
        errors.append(f"Error reading Paycom file for validation: {str(e)}")
    
    return len(errors) == 0, errors


def validate_output_path(path: Path) -> tuple[bool, list[str]]:
    """
    Validate output path is writable.
    
    Args:
        path: Path to the output Excel file
    
    Returns:
        Tuple of (is_valid, list of error messages)
    """
    errors = []
    
    # Check if parent directory exists or can be created
    parent = path.parent
    if parent and not parent.exists():
        try:
            parent.mkdir(parents=True, exist_ok=True)
        except PermissionError:
            errors.append(f"Cannot create output directory: {parent}")
            return False, errors
        except Exception as e:
            errors.append(f"Error creating output directory: {str(e)}")
            return False, errors
    
    # Check if file already exists and is writable
    if path.exists():
        try:
            # Try to open file for append to check if writable
            with open(path, 'a'):
                pass
        except PermissionError:
            errors.append(f"Output file is locked or not writable. Is it open in Excel? {path}")
            return False, errors
    
    return True, errors


# =============================================================================
# Normalization Functions
# =============================================================================

def ordinal(n: int) -> str:
    """Return ordinal string (1 -> '1st', 2 -> '2nd', etc.)."""
    if 10 <= n % 100 <= 20:
        suffix = "th"
    else:
        suffix = {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{n}{suffix}"


def normalize_shift(value) -> str | float:
    """
    Normalize shift labels:
      - 'Shift 1' -> '1st Shift'
      - '1st Shift' stays as is
      - '1st Shift Odd' stays as is
      - Unchanged if pattern unknown
    """
    if pd.isna(value):
        return np.nan
    s = str(value).strip()
    # Already in "1st Shift" or "1st Shift Odd" form
    if re.search(r"\b\d+(st|nd|rd|th)\s+Shift(?:\s+Odd)?\b", s, flags=re.I):
        return s
    # "Shift 1" -> "1st Shift"
    m = re.search(r"\bShift\s+(\d+)(?:\s+Odd)?\b", s, flags=re.I)
    if m:
        n = int(m.group(1))
        base = f"{ordinal(n)} Shift"
        # Check if "Odd" was in the original
        if "Odd" in s or "odd" in s:
            return f"{base} Odd"
        return base
    return s


def canonical_hour_type(value) -> str | float:
    """
    Map various hour descriptors/codes into canonical buckets.
    Falls back to original label if not in the map.
    """
    if pd.isna(value):
        return np.nan
    t = str(value).strip().lower()
    mapping = {
        # Regular
        "r": "Regular", "reg": "Regular", "regular": "Regular",
        # Overtime
        "ot": "OT", "overtime": "OT",
        # Holiday
        "hol": "HOL", "holiday": "HOL",
        # PTO
        "pto": "PTO", "pd7": "PTO", "paid time off": "PTO",
        # Sick
        "sick": "Sick", "sick leave": "Sick",
        # Executive Order Worked / similar
        "eo worked": "EO Worked", "eo": "EO Worked", "eoe": "EO Worked",
        "worked eo holiday": "EO Worked",
    }
    return mapping.get(t, value if isinstance(value, str) else str(value))


def clean_job_title(value) -> str | float:
    if pd.isna(value):
        return np.nan
    # Collapse repeated whitespace and strip
    return " ".join(str(value).split())


def load_and_clean_adp(path: Path, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """
    Expecting columns like:
      - 'Job title' -> Job Title
      - 'Shift' -> Shift
      - 'Unnamed: 1' (Hour Type code) -> Hour Type
      - 'Unnamed: 12' -> Hours
      - Optional: Date column for filtering
    
    Args:
        path: Path to ADP file
        start_date: Optional start date for filtering (YYYY-MM-DD)
        end_date: Optional end date for filtering (YYYY-MM-DD)
    
    Raises:
        FileValidationError: If file cannot be read
        ColumnMappingError: If required columns are missing
    """
    try:
        df = pd.read_excel(path)
    except FileNotFoundError:
        raise FileValidationError(f"ADP file not found: {path}")
    except PermissionError:
        raise FileValidationError(f"Cannot read ADP file - is it open in Excel? {path}")
    except Exception as e:
        raise FileValidationError(f"Error reading ADP file: {e}")
    
    # Check for date columns
    date_col = None
    for col in df.columns:
        if 'date' in str(col).lower() or 'period' in str(col).lower():
            date_col = col
            break
    
    rename_map = {
        "Job title": "Job Title",
        "Shift": "Shift",
        "Unnamed: 1": "Hour Type",
        "Unnamed: 12": "Hours",
    }
    
    if date_col:
        rename_map[date_col] = "Date"
    
    missing = [k for k in rename_map if k not in df.columns and k != date_col]
    if missing:
        raise ValueError(f"ADP file missing expected columns: {missing}")
    
    # Select columns
    cols = ["Job Title", "Shift", "Hour Type", "Hours"]
    if date_col:
        cols.append("Date")
    
    df = df.rename(columns=rename_map)[cols]
    
    # Apply date filtering if date column exists and dates provided
    if date_col and (start_date or end_date):
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        if start_date:
            start = pd.to_datetime(start_date)
            df = df[df["Date"] >= start]
            print(f"  ℹ️ Filtered ADP data from {start_date}")
        if end_date:
            end = pd.to_datetime(end_date)
            df = df[df["Date"] <= end]
            print(f"  ℹ️ Filtered ADP data to {end_date}")
    
    df["Job Title"] = df["Job Title"].apply(clean_job_title)
    df["Shift"] = df["Shift"].apply(normalize_shift)
    df["Hour Type"] = df["Hour Type"].apply(canonical_hour_type)
    df["Hours"] = pd.to_numeric(df["Hours"], errors="coerce")
    df = df.dropna(subset=["Job Title", "Shift", "Hour Type", "Hours"])
    df = df[df["Hours"] > 0]
    
    # Drop date column if it was only used for filtering
    if date_col and "Date" in df.columns:
        df = df.drop(columns=["Date"])
    
    return df


def load_and_clean_paycom(path: Path, start_date: str = None, end_date: str = None) -> pd.DataFrame:
    """
    Expecting columns like:
      - 'Job Titles Desc' -> Job Title
      - 'Shift Desc' -> Shift
      - 'Typedesc' -> Hour Type (e.g., Regular/Holiday/PTO)
      - 'Hours/Units' -> Hours
      - 'Register Type' -> used to filter to EARN lines
      - Optional: Date column for filtering
    
    Args:
        path: Path to Paycom file
        start_date: Optional start date for filtering (YYYY-MM-DD)
        end_date: Optional end date for filtering (YYYY-MM-DD)
    
    Raises:
        FileValidationError: If file cannot be read
        ColumnMappingError: If required columns are missing
    """
    try:
        df = pd.read_excel(path)
    except FileNotFoundError:
        raise FileValidationError(f"Paycom file not found: {path}")
    except PermissionError:
        raise FileValidationError(f"Cannot read Paycom file - is it open in Excel? {path}")
    except Exception as e:
        raise FileValidationError(f"Error reading Paycom file: {e}")
    
    # Check for date columns
    date_col = None
    for col in df.columns:
        if 'date' in str(col).lower() or 'period' in str(col).lower():
            date_col = col
            break
    
    rename_map = {
        "Job Titles Desc": "Job Title",
        "Shift Desc": "Shift",
        "Typedesc": "Hour Type",
        "Hours/Units": "Hours",
        "Register Type": "RegisterType",
    }
    
    if date_col:
        rename_map[date_col] = "Date"
    
    missing = [k for k in rename_map if k not in df.columns and k != date_col]
    if missing:
        raise ValueError(f"Paycom file missing expected columns: {missing}")
    
    # Select columns
    cols = ["Job Title", "Shift", "Hour Type", "Hours", "RegisterType"]
    if date_col:
        cols.append("Date")
    
    df = df.rename(columns=rename_map)[cols]
    
    # Apply date filtering if date column exists and dates provided
    if date_col and (start_date or end_date):
        df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
        if start_date:
            start = pd.to_datetime(start_date)
            df = df[df["Date"] >= start]
            print(f"  ℹ️ Filtered Paycom data from {start_date}")
        if end_date:
            end = pd.to_datetime(end_date)
            df = df[df["Date"] <= end]
            print(f"  ℹ️ Filtered Paycom data to {end_date}")
    
    df["Job Title"] = df["Job Title"].apply(clean_job_title)
    df["Shift"] = df["Shift"].apply(normalize_shift)
    df["Hour Type"] = df["Hour Type"].apply(canonical_hour_type)
    df["Hours"] = pd.to_numeric(df["Hours"], errors="coerce")
    # Only earnings with positive hours
    mask_earn = df["RegisterType"].astype(str).str.upper().eq("EARN")
    mask_hours = df["Hours"].notna() & (df["Hours"] > 0)
    df = df[mask_earn & mask_hours].drop(columns=["RegisterType"])
    
    # Drop date column if it was only used for filtering
    if date_col and "Date" in df.columns:
        df = df.drop(columns=["Date"])
    
    return df


def build_summary(adp_df: pd.DataFrame, paycom_df: pd.DataFrame, fte_denominator: float) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    combined = pd.concat([adp_df, paycom_df], ignore_index=True)
    # Rollup by Job/Shift/Hour Type
    summary = (
        combined.groupby(["Job Title", "Shift", "Hour Type"], as_index=False)["Hours"]
        .sum()
        .sort_values(["Job Title", "Shift", "Hour Type"])
        .reset_index(drop=True)
    )
    # FTE by Job/Shift
    fte = (
        summary.groupby(["Job Title", "Shift"], as_index=False)["Hours"]
        .sum()
        .rename(columns={"Hours": "Total Hours"})
    )
    fte["FTE"] = fte["Total Hours"] / fte_denominator
    # Pivot "structured chart"
    pivot = (
        summary.pivot_table(
            index=["Job Title", "Shift"],
            columns="Hour Type",
            values="Hours",
            aggfunc="sum",
            fill_value=0.0,
        )
        .reset_index()
    )
    # Ensure commonly expected columns present (helps with consistent output)
    for c in ["Regular", "OT", "HOL", "PTO", "Sick", "EO Worked"]:
        if c not in pivot.columns:
            pivot[c] = 0.0
    pivot = pivot.merge(fte, on=["Job Title", "Shift"], how="left")
    return combined, summary.merge(fte, on=["Job Title", "Shift"], how="left"), pivot


def load_official_and_compare(path: Path, summary: pd.DataFrame) -> pd.DataFrame:
    """
    Load the official "Vance 2024-2025 Payroll Hours 8-1-24 to 8-1-25.xlsx" style file
    and compare hour totals by Job/Shift/Hour Type.
    The file has row 2 as headers and data starting from row 3.
    """
    # Read SUMMARY sheet with proper header row (row 2, which is index 1)
    cmp_raw = pd.read_excel(path, sheet_name="SUMMARY", header=1)
    
    # Keep only data rows (exclude TOTALS row and empty rows)
    cmp = cmp_raw[cmp_raw["Job Title"].notna() & ~cmp_raw["Job Title"].str.contains("TOTALS", case=False, na=False)].copy()
    
    # The columns we care about from the official file
    # Note: "Regular" hours don't exist as a separate column in the official file
    rename_map = {
        "Job Title": "Job Title",
        "Hours": "Total Hours",
        "FTE": "FTE",
        "HOL": "HOL",  # Holiday
        "OT": "OT",    # Overtime
        "Bereav": "Bereav",  # Bereavement (if exists)
        "EO Worked": "EO Worked",  # Executive Order Worked
        "Retro Hours": "Retro Hours",
    }
    
    # Map PTO column (might be under different names)
    for col in cmp.columns:
        if "PTO" in str(col).upper() or "PAID TIME" in str(col).upper():
            rename_map[col] = "PTO"
        elif "SICK" in str(col).upper():
            rename_map[col] = "Sick"
    
    # Rename columns
    cmp = cmp.rename(columns=rename_map)
    
    # Extract shift including "Odd" designation (e.g., "1st Shift", "2nd Shift Odd")
    shift_extracted = cmp["Job Title"].str.extract(r"(\d+(?:st|nd|rd|th)\s+Shift(?:\s+Odd)?)", flags=re.I)
    cmp["Shift"] = shift_extracted[0].apply(normalize_shift)
    
    # Strip the shift suffix from Job Title (keep everything before the shift designation)
    cmp["Job Title"] = (
        cmp["Job Title"]
        .str.replace(r"\s*\d+(?:st|nd|rd|th)\s+Shift(?:\s+Odd)?.*", "", regex=True)
        .apply(clean_job_title)
    )
    
    # Convert numeric columns
    for col in ["Total Hours", "FTE", "HOL", "OT", "PTO", "Sick", "Bereav", "EO Worked", "Retro Hours"]:
        if col in cmp.columns:
            cmp[col] = pd.to_numeric(cmp[col], errors="coerce").fillna(0.0)
    
    # Long format by hour type (exclude Total Hours and FTE from melting)
    hour_type_cols = [c for c in ["HOL", "OT", "PTO", "Sick", "Bereav", "EO Worked", "Retro Hours"] if c in cmp.columns]
    
    if hour_type_cols:
        cmp_long = cmp.melt(
            id_vars=["Job Title", "Shift", "FTE", "Total Hours"],
            value_vars=hour_type_cols,
            var_name="Hour Type",
            value_name="Official Hours",
        )
        # Only keep rows with non-zero official hours
        cmp_long = cmp_long[cmp_long["Official Hours"] > 0].copy()
    else:
        # If no hour type columns found, create empty dataframe
        cmp_long = pd.DataFrame(columns=["Job Title", "Shift", "Hour Type", "Official Hours", "FTE", "Total Hours"])
    
    # Normalize our hour types to match official naming
    ours_long = summary[["Job Title", "Shift", "Hour Type", "Hours"]].copy()
    
    # Merge and compare
    comparison = ours_long.merge(
        cmp_long[["Job Title", "Shift", "Hour Type", "Official Hours", "FTE", "Total Hours"]],
        on=["Job Title", "Shift", "Hour Type"],
        how="outer"
    )
    
    comparison["Hours"] = comparison["Hours"].fillna(0.0)
    comparison["Official Hours"] = comparison["Official Hours"].fillna(0.0)
    comparison["Difference"] = comparison["Hours"] - comparison["Official Hours"]
    comparison["% Difference"] = np.where(
        comparison["Official Hours"] != 0,
        (comparison["Difference"] / comparison["Official Hours"]) * 100.0,
        np.nan,
    )
    
    return comparison.sort_values(["Job Title", "Shift", "Hour Type"]).reset_index(drop=True)


def create_summary_sheet(pivot: pd.DataFrame, fte_denominator: float) -> pd.DataFrame:
    """
    Create a SUMMARY sheet matching the official file format.
    Format: Job Title with shift included, Hours, FTE, then hour type columns.
    """
    # Create a copy to work with
    summary = pivot.copy()
    
    # Combine Job Title and Shift into a single column like "Driver System Operator 1st Shift"
    summary["Job Title"] = summary.apply(
        lambda row: f"{row['Job Title']} {row['Shift']}" if pd.notna(row['Shift']) else row['Job Title'],
        axis=1
    )
    
    # Drop the separate Shift column
    summary = summary.drop(columns=["Shift"])
    
    # Reorder columns to match official format
    # Start with Job Title, Total Hours, FTE
    fixed_cols = ["Job Title", "Total Hours", "FTE"]
    
    # Then hour type columns in a logical order
    hour_type_cols = []
    preferred_order = ["Bereav", "Bereavement", "Retro hours", "EO", "EO Worked", "HOL", "OT", "PTO", "Regular", "Sick"]
    
    # Add columns in preferred order if they exist
    for col in preferred_order:
        if col in summary.columns and col not in fixed_cols:
            hour_type_cols.append(col)
    
    # Add any remaining hour type columns not in the preferred list
    for col in summary.columns:
        if col not in fixed_cols and col not in hour_type_cols:
            hour_type_cols.append(col)
    
    # Combine all columns in the desired order
    final_cols = fixed_cols + hour_type_cols
    summary = summary[final_cols]
    
    # Add a TOTALS row at the bottom
    totals_row = {"Job Title": "TOTALS"}
    for col in summary.columns:
        if col != "Job Title":
            if col == "FTE":
                # FTE for totals is total hours / denominator
                totals_row[col] = summary["Total Hours"].sum() / fte_denominator
            else:
                # Sum numeric columns
                totals_row[col] = summary[col].sum()
    
    # Append totals row
    summary = pd.concat([summary, pd.DataFrame([totals_row])], ignore_index=True)
    
    return summary


def detect_period_mismatch(adp_df: pd.DataFrame, paycom_df: pd.DataFrame, 
                           official_total: float = None) -> dict:
    """
    Detect potential data period mismatches between ADP and Paycom files.
    
    Returns a dict with:
      - has_mismatch: bool
      - warnings: list of warning messages
      - adp_hours: total ADP hours
      - paycom_hours: total Paycom hours
      - combined_hours: total combined hours
      - official_hours: official total (if provided)
    """
    adp_total = adp_df["Hours"].sum()
    paycom_total = paycom_df["Hours"].sum()
    combined_total = adp_total + paycom_total
    
    warnings = []
    has_mismatch = False
    
    # Check 1: Is ADP significantly larger than Paycom?
    if adp_total > paycom_total * 1.5:
        warnings.append(f"⚠️ ADP hours ({adp_total:,.0f}) are significantly larger than Paycom hours ({paycom_total:,.0f})")
        warnings.append("   This may indicate ADP file contains multiple periods")
        has_mismatch = True
    
    # Check 2: If official total provided, compare
    if official_total:
        ratio = combined_total / official_total
        if ratio > 1.5:
            warnings.append(f"⚠️ Combined hours ({combined_total:,.0f}) are {ratio:.1f}x the official total ({official_total:,.0f})")
            warnings.append("   This suggests input files cover a longer period than official report")
            has_mismatch = True
        elif ratio < 0.7:
            warnings.append(f"⚠️ Combined hours ({combined_total:,.0f}) are only {ratio:.1%} of official total ({official_total:,.0f})")
            warnings.append("   This suggests input files may be missing data")
            has_mismatch = True
    
    # Check 3: Unusual ratio between systems
    system_ratio = adp_total / paycom_total if paycom_total > 0 else 0
    if system_ratio > 2.0:
        warnings.append(f"⚠️ ADP to Paycom ratio is {system_ratio:.1f}:1 (unusually high)")
        warnings.append("   Typically these should be more balanced for same period")
        has_mismatch = True
    
    return {
        "has_mismatch": has_mismatch,
        "warnings": warnings,
        "adp_hours": adp_total,
        "paycom_hours": paycom_total,
        "combined_hours": combined_total,
        "official_hours": official_total
    }

def create_metadata_sheet(adp_path: Path, paycom_path: Path, official_path: Path = None,
                          fte_denominator: float = 2080.0, period_check: dict = None) -> pd.DataFrame:
    """
    Create a metadata sheet with report information and generation details.
    """
    now = datetime.now()
    
    properties = [
        "Report Generated",
        "Generation Date",
        "Generation Time",
        "",
        "Input Files",
        "ADP File",
        "Paycom File",
        "Official File (Comparison)",
        "",
        "Configuration",
        "FTE Denominator (hours/year)",
        "",
        "Output Information",
        "Total Worksheets",
        "Report Format Version"
    ]
    
    values = [
        now.strftime("%B %d, %Y at %I:%M %p"),
        now.strftime("%Y-%m-%d"),
        now.strftime("%H:%M:%S"),
        "",
        "",
        adp_path.name,
        paycom_path.name,
        official_path.name if official_path else "Not provided",
        "",
        "",
        str(fte_denominator),
        "",
        "",
        "6-7 sheets (depending on comparison)",
        "2.0"
    ]
    
    # Add period mismatch warnings if detected
    if period_check and period_check.get("has_mismatch"):
        properties.extend(["", "Data Period Warnings", "ADP Hours", "Paycom Hours", "Combined Hours"])
        values.extend([
            "",
            "⚠️ Potential period mismatch detected",
            f"{period_check['adp_hours']:,.0f}",
            f"{period_check['paycom_hours']:,.0f}",
            f"{period_check['combined_hours']:,.0f}"
        ])
        
        if period_check.get("official_hours"):
            properties.append("Official Hours")
            values.append(f"{period_check['official_hours']:,.0f}")
    
    metadata = {
        "Property": properties,
        "Value": values
    }
    
    return pd.DataFrame(metadata)


def main():
    parser = argparse.ArgumentParser(description="Build structured hours report and FTEs from ADP and Paycom exports.")
    parser.add_argument("--adp", required=True, help="Path to ADP Excel file (e.g., 'vance adp.xlsx')")
    parser.add_argument("--paycom", required=True, help="Path to Paycom Excel file (e.g., 'vance paycom.xlsx')")
    parser.add_argument("--out", required=True, help="Path to output Excel file")
    parser.add_argument("--official", default=None, help="(Optional) Path to official summary Excel for comparison")
    parser.add_argument("--fte-denominator", type=float, default=2080.0, help="Hours per 1.0 FTE (default: 2080)")
    parser.add_argument("--adp-start", default=None, help="(Optional) Start date for ADP data filtering (YYYY-MM-DD)")
    parser.add_argument("--adp-end", default=None, help="(Optional) End date for ADP data filtering (YYYY-MM-DD)")
    parser.add_argument("--paycom-start", default=None, help="(Optional) Start date for Paycom data filtering (YYYY-MM-DD)")
    parser.add_argument("--paycom-end", default=None, help="(Optional) End date for Paycom data filtering (YYYY-MM-DD)")
    parser.add_argument("-v", "--verbose", action="store_true", help="Enable verbose output")
    args = parser.parse_args()

    adp_path = Path(args.adp).expanduser().resolve()
    paycom_path = Path(args.paycom).expanduser().resolve()
    out_path = Path(args.out).expanduser().resolve()
    official_path = Path(args.official).expanduser().resolve() if args.official else None

    # =========================================================================
    # Phase 1: Validate input files
    # =========================================================================
    print("=" * 60)
    print("PAYROLL HOURS REPORT BUILDER")
    print("=" * 60)
    print()
    print("Step 1: Validating input files...")
    
    validation_failed = False
    
    # Validate ADP file
    is_valid, errors = validate_excel_file(adp_path, "ADP")
    if not is_valid:
        for error in errors:
            print(f"  ❌ {error}")
        validation_failed = True
    else:
        is_valid, errors = validate_adp_columns(adp_path)
        if not is_valid:
            for error in errors:
                print(f"  ❌ {error}")
            validation_failed = True
        else:
            print(f"  ✓ ADP file validated: {adp_path.name}")
    
    # Validate Paycom file
    is_valid, errors = validate_excel_file(paycom_path, "Paycom")
    if not is_valid:
        for error in errors:
            print(f"  ❌ {error}")
        validation_failed = True
    else:
        is_valid, errors = validate_paycom_columns(paycom_path)
        if not is_valid:
            for error in errors:
                print(f"  ❌ {error}")
            validation_failed = True
        else:
            print(f"  ✓ Paycom file validated: {paycom_path.name}")
    
    # Validate official file if provided
    if official_path:
        is_valid, errors = validate_excel_file(official_path, "Official")
        if not is_valid:
            for error in errors:
                print(f"  ❌ {error}")
            validation_failed = True
        else:
            print(f"  ✓ Official file validated: {official_path.name}")
    
    # Validate output path
    is_valid, errors = validate_output_path(out_path)
    if not is_valid:
        for error in errors:
            print(f"  ❌ {error}")
        validation_failed = True
    else:
        print(f"  ✓ Output path validated: {out_path}")
    
    if validation_failed:
        print()
        print("❌ Validation failed. Please fix the errors above and try again.")
        sys.exit(1)
    
    print()
    print("Step 2: Loading and cleaning data...")
    
    # Load & clean with optional date filtering
    try:
        adp_df = load_and_clean_adp(adp_path, args.adp_start, args.adp_end)
        print(f"  ✓ ADP: {len(adp_df):,} records loaded")
        
        paycom_df = load_and_clean_paycom(paycom_path, args.paycom_start, args.paycom_end)
        print(f"  ✓ Paycom: {len(paycom_df):,} records loaded")
    except (FileValidationError, ColumnMappingError, DataProcessingError) as e:
        print(f"  ❌ {e}")
        sys.exit(1)
    except Exception as e:
        print(f"  ❌ Unexpected error loading data: {e}")
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)
    
    print()
    print("Step 3: Building report...")

    # Build summaries
    combined, summary_with_fte, pivot = build_summary(adp_df, paycom_df, args.fte_denominator)

    # Detect period mismatches
    official_total = None
    if official_path and official_path.exists():
        # Get official total from comparison
        comparison_df = load_official_and_compare(official_path, summary_with_fte[["Job Title", "Shift", "Hour Type", "Hours"]])
        if "Official Hours" in comparison_df.columns:
            official_total = comparison_df["Official Hours"].sum()
    
    period_check = detect_period_mismatch(adp_df, paycom_df, official_total)
    
    # Print warnings if detected
    if period_check["has_mismatch"]:
        print("\n" + "="*60)
        print("⚠️  DATA PERIOD MISMATCH DETECTED")
        print("="*60)
        for warning in period_check["warnings"]:
            print(warning)
        print("\nRecommendations:")
        print("  1. Verify the time periods covered by your input files")
        print("  2. Use --adp-start/--adp-end to filter ADP data if needed")
        print("  3. Use --paycom-start/--paycom-end to filter Paycom data if needed")
        print("  4. Check the Report Info sheet in the output for details")
        print("="*60 + "\n")

    # Optional comparison
    comparison = None
    if official_path and official_path.exists():
        comparison = load_official_and_compare(official_path, summary_with_fte[["Job Title", "Shift", "Hour Type", "Hours"]])

    # Create official-format summary sheet
    summary_official = create_summary_sheet(pivot, args.fte_denominator)
    
    # Create metadata sheet with period check info
    metadata = create_metadata_sheet(adp_path, paycom_path, official_path, args.fte_denominator, period_check)
    
    # Get generation timestamp for display
    generation_date = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    
    # Write Excel
    with pd.ExcelWriter(out_path, engine="xlsxwriter") as writer:
        workbook = writer.book
        
        # Add Report Info sheet first
        metadata.to_excel(writer, sheet_name="Report Info", index=False)
        
        # Format the Report Info sheet
        worksheet = writer.sheets["Report Info"]
        worksheet.set_column('A:A', 30)  # Property column width
        worksheet.set_column('B:B', 50)  # Value column width
        
        # Add header format
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#4472C4',
            'font_color': 'white',
            'border': 1
        })
        
        # Add section header format
        section_format = workbook.add_format({
            'bold': True,
            'bg_color': '#E7E6E6',
            'border': 1
        })
        
        # Format the header row
        for col_num, value in enumerate(metadata.columns.values):
            worksheet.write(0, col_num, value, header_format)
        
        # Add warning format
        warning_format = workbook.add_format({
            'bold': True,
            'bg_color': '#FFF3CD',
            'font_color': '#856404',
            'border': 1
        })
        
        # Format section headers (rows with empty values)
        for idx, row in metadata.iterrows():
            if row['Property'] in ['Input Files', 'Configuration', 'Output Information']:
                worksheet.write(idx + 1, 0, row['Property'], section_format)
                worksheet.write(idx + 1, 1, row['Value'], section_format)
            elif row['Property'] == 'Data Period Warnings':
                worksheet.write(idx + 1, 0, row['Property'], warning_format)
                worksheet.write(idx + 1, 1, row['Value'], warning_format)
        
        # Write SUMMARY sheet (matching official format)
        summary_official.to_excel(writer, sheet_name="SUMMARY", index=False)
        
        # Add generation date to SUMMARY sheet
        summary_worksheet = writer.sheets["SUMMARY"]
        date_format = workbook.add_format({
            'italic': True,
            'font_color': '#666666',
            'font_size': 9
        })
        summary_worksheet.write(len(summary_official) + 2, 0,
                              f"Report generated: {generation_date}", date_format)
        
        # Then write all the detailed sheets
        combined.to_excel(writer, sheet_name="Detail (Combined)", index=False)
        summary_with_fte.to_excel(writer, sheet_name="Summary by Job-Shift-Type", index=False)
        pivot.to_excel(writer, sheet_name="Pivot (Structured Chart)", index=False)
        
        # FTE only
        fte_only = summary_with_fte.groupby(["Job Title", "Shift"], as_index=False)["Hours"].sum().rename(columns={"Hours": "Total Hours"})
        fte_only["FTE"] = fte_only["Total Hours"] / args.fte_denominator
        fte_only.to_excel(writer, sheet_name="FTE by Job-Shift", index=False)
        
        if comparison is not None:
            comparison.to_excel(writer, sheet_name="Comparison vs Official", index=False)

    print()
    print("=" * 60)
    print("✓ SUCCESS!")
    print("=" * 60)
    print(f"  Report written to: {out_path}")
    print(f"  Generated on: {generation_date}")
    print(f"  Total records processed: {len(combined):,}")
    print("=" * 60)


if __name__ == "__main__":
    main()
