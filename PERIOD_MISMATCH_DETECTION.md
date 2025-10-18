# Data Period Mismatch Detection & Correction

## 🎯 New Feature: Automatic Period Mismatch Detection

The Payroll Hours Report Builder now includes **automatic detection of data period mismatches** and tools to correct them!

## What It Does

### Automatic Detection

The system analyzes your input files and checks for:

1. **ADP vs Paycom imbalance**: If ADP hours are 1.5x larger than Paycom
2. **Official comparison**: If combined hours differ significantly from official totals
3. **System ratio**: If the ratio between systems seems unusual

### Visual Warnings

When a mismatch is detected:

✅ **Console output** shows detailed warnings:
```
============================================================
⚠️  DATA PERIOD MISMATCH DETECTED
============================================================
⚠️ ADP hours (41,048) are significantly larger than Paycom hours (21,301)
   This may indicate ADP file contains multiple periods
⚠️ Combined hours (62,350) are 1.7x the official total (35,839)
   This suggests input files cover a longer period than official report

Recommendations:
  1. Verify the time periods covered by your input files
  2. Use --adp-start/--adp-end to filter ADP data if needed
  3. Use --paycom-start/--paycom-end to filter Paycom data if needed
  4. Check the Report Info sheet in the output for details
============================================================
```

✅ **Report Info sheet** includes a highlighted warning section:
```
┌───────────────────────────┬──────────────────────────────────┐
│ Data Period Warnings      │ ⚠️ Potential period mismatch detected│
│ ADP Hours                 │ 41,048                            │
│ Paycom Hours              │ 21,301                            │
│ Combined Hours            │ 62,350                            │
│ Official Hours            │ 35,839                            │
└───────────────────────────┴──────────────────────────────────┘
```

## How to Use

### Option 1: Let the System Detect Issues

Run normally - the system will automatically detect and warn you:

```bash
python build_hours_report.py \
    --adp "vance adp.xlsx" \
    --paycom "vance paycom.xlsx" \
    --out "report.xlsx" \
    --official "official summary.xlsx"
```

If there's a mismatch, you'll see warnings in the console and Report Info sheet.

### Option 2: Filter by Date Range (if files have date columns)

If your input files include date columns, you can filter them:

**Filter ADP to Aug-Dec 2024:**
```bash
python build_hours_report.py \
    --adp "vance adp.xlsx" \
    --adp-start "2024-08-01" \
    --adp-end "2024-12-31" \
    --paycom "vance paycom.xlsx" \
    --out "report.xlsx"
```

**Filter both systems:**
```bash
python build_hours_report.py \
    --adp "vance adp.xlsx" \
    --adp-start "2024-08-01" \
    --adp-end "2024-12-31" \
    --paycom "vance paycom.xlsx" \
    --paycom-start "2025-01-01" \
    --paycom-end "2025-08-01" \
    --out "report.xlsx"
```

### Option 3: Use Period-Specific Files

The best approach is to obtain exports for specific periods:

```bash
# Get separate exports:
# - ADP: Aug 1, 2024 → Dec 31, 2024
# - Paycom: Jan 1, 2025 → Aug 1, 2025

python build_hours_report.py \
    --adp "ADP_Aug-Dec_2024.xlsx" \
    --paycom "Paycom_Jan-Aug_2025.xlsx" \
    --out "report.xlsx"
```

## Detection Logic

### Check 1: System Imbalance
```python
if adp_hours > paycom_hours * 1.5:
    # Warning: ADP may contain multiple periods
```

**Example:**
- ADP: 41,048 hours
- Paycom: 21,301 hours
- Ratio: 1.93:1 (triggers warning)

### Check 2: Official Comparison
```python
if combined / official > 1.5:
    # Warning: Input files cover longer period
elif combined / official < 0.7:
    # Warning: Input files missing data
```

**Example:**
- Combined: 62,350 hours
- Official: 35,839 hours
- Ratio: 1.74x (triggers warning)

### Check 3: Unusual System Ratio
```python
if adp / paycom > 2.0:
    # Warning: Unusually high ratio
```

## Command Line Options

### New Date Filtering Parameters

```bash
--adp-start YYYY-MM-DD      # Filter ADP from this date
--adp-end YYYY-MM-DD        # Filter ADP to this date
--paycom-start YYYY-MM-DD   # Filter Paycom from this date
--paycom-end YYYY-MM-DD     # Filter Paycom to this date
```

### Complete Example

```bash
python build_hours_report.py \
    --adp "vance adp.xlsx" \
    --adp-start "2024-08-01" \
    --adp-end "2024-12-31" \
    --paycom "vance paycom.xlsx" \
    --paycom-start "2025-01-01" \
    --paycom-end "2025-08-01" \
    --out "Vance_Report.xlsx" \
    --official "Official_Summary.xlsx" \
    --fte-denominator 2080
```

## Requirements for Date Filtering

Date filtering requires your input files to have a date column. The system automatically looks for columns with:
- "date" in the name (case-insensitive)
- "period" in the name (case-insensitive)

If found, the date column will be used for filtering. If not found, filtering parameters are ignored.

## GUI Integration

The PyQt5 GUI can be extended to include date filtering:

**Future Enhancement:**
```python
# Add date range selectors to the GUI
adp_start_date = QDateEdit()
adp_end_date = QDateEdit()
paycom_start_date = QDateEdit()
paycom_end_date = QDateEdit()
```

## Report Output

### Report Info Sheet

When a mismatch is detected, the Report Info sheet includes:

```
Property                    Value
─────────────────────────── ──────────────────────────
Report Generated            October 18, 2025 at 3:30 PM
...
Data Period Warnings        ⚠️ Potential period mismatch detected
ADP Hours                   41,048
Paycom Hours                21,301
Combined Hours              62,350
Official Hours              35,839
```

**Formatting:**
- Warning section has yellow background
- Dark yellow text
- Bold text
- Stands out visually

### Console Output

Clear, actionable warnings with recommendations:

```
⚠️ ADP hours (41,048) are significantly larger than Paycom hours (21,301)
   This may indicate ADP file contains multiple periods

Recommendations:
  1. Verify the time periods covered by your input files
  2. Use --adp-start/--adp-end to filter ADP data if needed
  3. Use --paycom-start/--paycom-end to filter Paycom data if needed
  4. Check the Report Info sheet in the output for details
```

## Use Cases

### Scenario 1: Historical Data Cleanup

**Problem:** ADP file contains 18 months of historical data

**Solution:**
```bash
python build_hours_report.py \
    --adp "historical_adp.xlsx" \
    --adp-start "2024-08-01" \
    --adp-end "2024-12-31" \
    --paycom "current_paycom.xlsx" \
    --out "clean_report.xlsx"
```

### Scenario 2: System Transition Period

**Problem:** Overlapping periods during system transition

**Solution:**
```bash
# Use ADP for old period
python build_hours_report.py \
    --adp "all_adp.xlsx" \
    --adp-start "2024-08-01" \
    --adp-end "2024-12-31" \
    --paycom "all_paycom.xlsx" \
    --paycom-start "2025-01-01" \
    --out "transition_report.xlsx"
```

### Scenario 3: Data Quality Check

**Problem:** Unsure if files cover correct periods

**Solution:**
```bash
# Run without filtering to see warnings
python build_hours_report.py \
    --adp "adp.xlsx" \
    --paycom "paycom.xlsx" \
    --official "official.xlsx" \
    --out "check_report.xlsx"

# System will detect and report issues
# Then correct based on recommendations
```

## Troubleshooting

### "No date column found"

**Problem:** Date filtering not working

**Solution:**
1. Check if your files have a date column
2. Column name must contain "date" or "period"
3. If no date column exists, use period-specific file exports instead

### "Still seeing mismatches after filtering"

**Problem:** Warnings persist after date filtering

**Solution:**
1. Verify the date ranges match your intended periods
2. Check the console output to see what dates were actually filtered
3. Inspect the source files to confirm data periods
4. Consider using separate file exports instead

### "Warnings but data looks correct"

**Problem:** False positive warnings

**Solution:**
- The thresholds are set conservatively
- If your use case is unusual (e.g., part-time facility), warnings may appear
- Check the actual numbers in Report Info sheet
- If data is correct, you can ignore the warnings

## Benefits

✅ **Early Detection**: Catch period mismatches before analysis  
✅ **Automatic Warnings**: No manual checking required  
✅ **Clear Guidance**: Actionable recommendations  
✅ **Flexible Correction**: Multiple ways to fix issues  
✅ **Documentation**: Warnings saved in report for audit trail  
✅ **Backwards Compatible**: Works with existing workflows  

## Technical Details

### Detection Algorithm

```python
def detect_period_mismatch(adp_df, paycom_df, official_total):
    adp_total = adp_df["Hours"].sum()
    paycom_total = paycom_df["Hours"].sum()
    
    # Check 1: System imbalance
    if adp_total > paycom_total * 1.5:
        warn("ADP may contain multiple periods")
    
    # Check 2: Official comparison
    if official_total:
        if combined / official > 1.5:
            warn("Longer period than official")
        elif combined / official < 0.7:
            warn("Missing data")
    
    # Check 3: Unusual ratio
    if adp_total / paycom_total > 2.0:
        warn("Unusually high ratio")
```

### Date Filtering

```python
def load_and_clean_adp(path, start_date, end_date):
    # Find date column
    date_col = find_date_column(df)
    
    if date_col and start_date:
        df["Date"] = pd.to_datetime(df["Date"])
        df = df[df["Date"] >= start_date]
    
    if date_col and end_date:
        df = df[df["Date"] <= end_date]
```

## Summary

The Period Mismatch Detection feature provides:

1. **Automatic detection** of data period issues
2. **Clear warnings** in console and reports
3. **Date filtering options** for correction
4. **Detailed recommendations** for resolution
5. **Professional formatting** in output reports

No more manual checking - the system does it for you! 🎉