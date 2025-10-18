#!/usr/bin/env python3
"""
Interactive wrapper for build_hours_report.py
Prompts the user for file paths instead of requiring command-line arguments.
"""

import os
import sys
from pathlib import Path
import subprocess


def prompt_file(prompt_text: str, must_exist: bool = True, default: str = None) -> str:
    """Prompt for a file path with validation."""
    while True:
        if default:
            path = input(f"{prompt_text} (default: {default}): ").strip()
            if not path:
                path = default
        else:
            path = input(f"{prompt_text}: ").strip()
        
        if not path:
            print("❌ Path cannot be empty. Please try again.")
            continue
        
        # Expand user home directory
        path = os.path.expanduser(path)
        
        if must_exist:
            if not os.path.exists(path):
                print(f"❌ File not found: {path}")
                retry = input("Would you like to try again? (y/n): ").strip().lower()
                if retry != 'y':
                    return None
                continue
        
        return path


def prompt_yes_no(prompt_text: str, default: bool = False) -> bool:
    """Prompt for yes/no answer."""
    default_str = "Y/n" if default else "y/N"
    response = input(f"{prompt_text} ({default_str}): ").strip().lower()
    
    if not response:
        return default
    
    return response in ['y', 'yes']


def main():
    print("=" * 80)
    print("PAYROLL HOURS REPORT BUILDER - INTERACTIVE MODE")
    print("=" * 80)
    print()
    print("This tool combines ADP and Paycom exports into a formatted FTE report.")
    print()
    
    # Prompt for ADP file
    print("Step 1: ADP Export File")
    print("-" * 40)
    adp_path = prompt_file("Enter path to ADP Excel file")
    if not adp_path:
        print("Cancelled.")
        return
    print()
    
    # Prompt for Paycom file
    print("Step 2: Paycom Export File")
    print("-" * 40)
    paycom_path = prompt_file("Enter path to Paycom Excel file")
    if not paycom_path:
        print("Cancelled.")
        return
    print()
    
    # Prompt for output file
    print("Step 3: Output File")
    print("-" * 40)
    default_output = "Reports/Payroll_Hours_Report.xlsx"
    out_path = prompt_file(
        "Enter path for output Excel file",
        must_exist=False,
        default=default_output
    )
    if not out_path:
        print("Cancelled.")
        return
    
    # Create output directory if needed
    out_dir = os.path.dirname(out_path)
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
        print(f"✓ Created directory: {out_dir}")
    print()
    
    # Prompt for optional official comparison file
    print("Step 4: Optional Comparison (Optional)")
    print("-" * 40)
    use_official = prompt_yes_no("Compare against official summary file?", default=False)
    
    official_path = None
    if use_official:
        official_path = prompt_file("Enter path to official summary Excel file")
        if not official_path:
            print("Skipping comparison.")
    print()
    
    # Prompt for FTE denominator
    print("Step 5: FTE Calculation (Optional)")
    print("-" * 40)
    use_custom_fte = prompt_yes_no("Use custom FTE denominator? (default: 2080)", default=False)
    
    fte_denominator = 2080.0
    if use_custom_fte:
        while True:
            try:
                fte_str = input("Enter FTE denominator (hours per year): ").strip()
                fte_denominator = float(fte_str)
                if fte_denominator <= 0:
                    print("❌ FTE denominator must be positive.")
                    continue
                break
            except ValueError:
                print("❌ Please enter a valid number.")
    print()
    
    # Build command
    print("=" * 80)
    print("GENERATING REPORT")
    print("=" * 80)
    print()
    
    cmd = [
        sys.executable,
        "build_hours_report.py",
        "--adp", adp_path,
        "--paycom", paycom_path,
        "--out", out_path,
        "--fte-denominator", str(fte_denominator)
    ]
    
    if official_path:
        cmd.extend(["--official", official_path])
    
    print("Command:")
    print(" ".join(cmd))
    print()
    
    # Run the command
    try:
        result = subprocess.run(cmd, check=True, capture_output=False)
        print()
        print("=" * 80)
        print("SUCCESS!")
        print("=" * 80)
        print()
        print(f"Report generated: {out_path}")
        print()
        print("The report contains:")
        print("  • SUMMARY - Official format (first sheet)")
        print("  • Detail (Combined) - All raw records")
        print("  • Summary by Job-Shift-Type - Aggregated data")
        print("  • Pivot (Structured Chart) - Wide format view")
        print("  • FTE by Job-Shift - FTE calculations")
        if official_path:
            print("  • Comparison vs Official - Side-by-side comparison")
        print()
        
    except subprocess.CalledProcessError as e:
        print()
        print("=" * 80)
        print("ERROR")
        print("=" * 80)
        print()
        print(f"Failed to generate report. Exit code: {e.returncode}")
        print()
        print("Please check:")
        print("  • File paths are correct")
        print("  • Files have the expected column structure")
        print("  • You have pandas, numpy, xlsxwriter installed")
        print()
    except Exception as e:
        print()
        print("=" * 80)
        print("ERROR")
        print("=" * 80)
        print()
        print(f"Unexpected error: {e}")
        print()


if __name__ == "__main__":
    main()