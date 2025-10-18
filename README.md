# Payroll Hours Report Builder

A Python tool to combine ADP and Paycom hour exports into structured FTE reports with optional comparison against official summaries.

## Features

- Combines multiple payroll system exports (ADP + Paycom)
- Normalizes job titles, shifts, and hour types
- Calculates Full-Time Equivalents (FTE)
- Generates comprehensive Excel reports with multiple views
- Optional comparison against official payroll summaries

## Quick Start ⚡

The easiest way to run the Payroll Report Builder is using the provided launch scripts:

### macOS / Linux

```bash
cd Kelly_App
./launch.sh
```

### Windows

```cmd
cd Kelly_App
launch.bat
```

**What the launch script does:**
1. ✅ Checks if Python is installed
2. 🔧 Creates a virtual environment (if needed)
3. 📦 Installs all required dependencies
4. 🚀 Launches the modern PyQt5 GUI

**First time setup takes ~30 seconds. Subsequent launches are instant!**

## Requirements

### Python Packages
```bash
pip install pandas numpy xlsxwriter openpyxl
```

### GUI Support

**For tkinter version (run_gui.py):**
- Built-in with Python, no additional packages needed
- If you see a Tk deprecation warning on macOS:
  ```bash
  brew install python-tk@3.10  # or your Python version
  ```

**For PyQt5 version (run_gui_pyqt.py):**
```bash
pip install -r requirements-pyqt.txt
```
Or install PyQt5 directly:
```bash
pip install PyQt5
```

**Note:** The tkinter GUI works perfectly with system Tk (deprecation warning is suppressed). PyQt5 provides a more modern, professional appearance but requires installation.

## Usage

### GUI Mode (Easiest) 🌟

**⭐ RECOMMENDED: PyQt5 Version (Modern, Professional)**

```bash
# Install PyQt5 (one-time setup)
pip install PyQt5

# Run the application
python run_gui_pyqt.py
```

**Why PyQt5?**
- ✅ Professional, modern appearance
- ✅ Works reliably on all platforms
- ✅ Better styling and animations
- ✅ Industry-standard framework
- ✅ Superior user experience

**Alternative: tkinter Version (Backup)**
```bash
python run_gui.py
```
*No installation required but provides a more basic interface.*

**Both versions feature:**
- Professional popup progress dialogs
- File picker dialogs for all inputs
- Success/error result windows with details
- Thread-safe progress updates
- Open report and folder buttons
- Date and timestamp tracking

**See [RECOMMENDED_SETUP.md](RECOMMENDED_SETUP.md) for quick start guide.**
**See [GUI_COMPARISON.md](GUI_COMPARISON.md) for detailed comparison.**

A window will open with:
1. **Browse buttons** for ADP and Paycom files
2. **Save dialog** for output location
3. **Optional comparison** checkbox with file picker
4. **FTE denominator** field (default: 2080)
5. **Generate Report** button

### Interactive Mode (Terminal)

Run the interactive script and follow the prompts:

```bash
python run_interactive.py
```

The script will guide you through:
1. Selecting the ADP file
2. Selecting the Paycom file
3. Choosing output location (default: Reports/Payroll_Hours_Report.xlsx)
4. Optional: Compare against official summary
5. Optional: Custom FTE denominator

### Command Line Mode

#### Basic Report (without comparison)
```bash
python build_hours_report.py \
    --adp "path/to/adp.xlsx" \
    --paycom "path/to/paycom.xlsx" \
    --out "output_report.xlsx"
```

#### Report with Official Comparison
```bash
python build_hours_report.py \
    --adp "path/to/adp.xlsx" \
    --paycom "path/to/paycom.xlsx" \
    --out "output_report.xlsx" \
    --official "path/to/official_summary.xlsx"
```

#### Custom FTE Denominator
```bash
python build_hours_report.py \
    --adp "path/to/adp.xlsx" \
    --paycom "path/to/paycom.xlsx" \
    --out "output_report.xlsx" \
    --fte-denominator 2088
```

## Input File Requirements

### ADP File
Expected columns:
- `Job title` - Job position name
- `Shift` - Shift designation
- `Unnamed: 1` - Hour type code (R, OT, HOL, PTO, etc.)
- `Unnamed: 12` - Hours worked

### Paycom File
Expected columns:
- `Job Titles Desc` - Job position name
- `Shift Desc` - Shift designation
- `Typedesc` - Hour type description
- `Hours/Units` - Hours worked
- `Register Type` - Must be "EARN" for earnings records

### Official Summary File (Optional)
Expected format:
- Sheet: "SUMMARY"
- Row 2: Headers (Job Title, Hours, FTE, HOL, OT, PTO, Sick, etc.)
- Data rows with job titles including shift designation

## Output Report

The generated Excel file contains the following sheets:

1. **Report Info** - 📋 NEW! Metadata including generation date, time, input files, and configuration
2. **SUMMARY** - Official format summary with generation timestamp
3. **Detail (Combined)** - All individual hour records from both systems
4. **Summary by Job-Shift-Type** - Aggregated hours by job, shift, and hour type with FTE
5. **Pivot (Structured Chart)** - Wide-format view with hour types as columns
6. **FTE by Job-Shift** - FTE summary by job and shift
7. **Comparison vs Official** - (If --official provided) Side-by-side comparison with differences

### Report Info Sheet (New!)

The first sheet now contains important metadata:
- **Report Generated**: Full date and time (e.g., "January 18, 2025 at 03:14 PM")
- **Generation Date**: ISO format date (YYYY-MM-DD)
- **Generation Time**: 24-hour time format
- **Input Files**: Names of ADP and Paycom files used
- **Configuration**: FTE denominator setting
- **Output Information**: Number of worksheets and version

The SUMMARY sheet also includes a timestamp footer showing when the report was generated.

## Hour Type Normalization

The tool automatically normalizes various hour type codes:

- **Regular**: R, Reg, Regular
- **Overtime**: OT, Overtime
- **Holiday**: HOL, Holiday
- **PTO**: PTO, PD7, Paid Time Off
- **Sick**: Sick, Sick Leave
- **EO Worked**: EO, EOE, EO Worked, Worked EO Holiday

## Shift Normalization

Shift labels are standardized:
- "Shift 1" → "1st Shift"
- "Shift 2" → "2nd Shift"
- "1st Shift Odd" preserved as-is

## FTE Calculation

Default: 2,080 hours per year (40 hours/week × 52 weeks)

FTE = Total Hours / FTE Denominator

## Example

```bash
python build_hours_report.py \
    --adp "vance adp.xlsx" \
    --paycom "vance paycom.xlsx" \
    --out "Vance_Hours_FTE_Report.xlsx" \
    --official "Vance 2024-2025 Payroll Hours.xlsx"
```

## Comparison Notes

When comparing against official summaries:
- The official file may not include "Regular" hours as a separate category
- Discrepancies may reflect different reporting methodologies
- Use the comparison to identify data quality issues or reporting differences

## GUI Features

### Enhanced Popup Dialogs (New!)

Both GUI versions now feature professional popup windows:

**Progress Dialog:**
- Modal window with animated progress bar
- Real-time status updates
- Step-by-step progress messages
- Cannot be dismissed until complete

**Success Dialog:**
- ✅ Green checkmark icon
- Report details and file location
- List of generated worksheets
- Formatted output summary

**Error Dialog:**
- ❌ Red X icon
- Clear error message
- Scrollable error details
- Stack trace for debugging

### Thread-Safe Updates

Both implementations use proper threading:
- **tkinter**: Uses `threading.Thread` with `root.after()` for GUI updates
- **PyQt5**: Uses `QThread` with signals/slots for automatic thread safety

### Professional Styling

- Modern color schemes
- Hover effects on buttons
- Clear visual hierarchy
- Emoji icons for better UX
- Responsive layouts

## Troubleshooting

**Missing columns error**: Verify your input files have the expected column names

**Empty output**: Check that your files contain EARN records (Paycom) or valid hour entries (ADP)

**Large differences in comparison**: The official summary may use different time periods or exclude regular hours

**GUI not showing**:
- For tkinter: Ensure Python includes tkinter support
- For PyQt5: Install with `pip install PyQt5`

**GUI freezing**: This should not happen with the updated versions - both now use proper threading