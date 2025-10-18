# Payroll Report Builder - Quick Reference

## 🚀 Launch the Application

### One-Line Launch

**macOS/Linux:**
```bash
cd Kelly_App && ./launch.sh
```

**Windows:**
```cmd
cd Kelly_App && launch.bat
```

---

## 📋 Step-by-Step Usage

### Step 1: Select ADP File
Click **"Browse ADP File"** → Select your ADP export (`.xlsx`)

### Step 2: Select Paycom File
Click **"Browse Paycom File"** → Select your Paycom export (`.xlsx`)

### Step 3: Choose Output Location
Click **"Save Report As"** → Choose where to save the report

### Step 4: Optional Comparison
- ☑️ Check **"Compare with Official Summary"** (optional)
- Click **"Browse Official File"** if comparison enabled

### Step 5: Generate Report
Click **"Generate Report"** button

### Step 6: Monitor Progress
- Watch the **modal progress window** for status updates
- Progress bar shows completion percentage
- Status messages update in real-time

### Step 7: View Results
- **Success window** appears when complete
- Click **"Open Report"** to view Excel file
- Click **"Open Folder"** to see output directory

---

## 📊 Output Sheets

| Sheet Name | Contents |
|------------|----------|
| **Report Info** | Metadata, timestamps, warnings |
| **SUMMARY** | Official format with FTE |
| **Detail (Combined)** | All individual records |
| **Summary by Job-Shift-Type** | Aggregated hours |
| **Pivot (Structured Chart)** | Wide-format view |
| **FTE by Job-Shift** | FTE by position |
| **Comparison vs Official** | Differences (if enabled) |

---

## ⚙️ Configuration Options

### FTE Denominator
- **Default**: 2080 hours (40 hrs/week × 52 weeks)
- **Modify**: Change value in GUI before generating

### Comparison Mode
- **Enabled**: Shows side-by-side comparison with official summary
- **Disabled**: Generates report without comparison

---

## 🔍 What to Look For

### Report Info Sheet
- ✅ Generation timestamp
- ✅ Input file names
- ⚠️ Data quality warnings
- ℹ️ Configuration settings

### Summary Sheet
- Total hours by job and shift
- FTE calculations
- Hour type breakdowns (Regular, OT, PTO, etc.)

### Comparison Sheet (if enabled)
- Side-by-side official vs. calculated
- Difference columns
- Variance analysis

---

## ⚠️ Common Warnings

### Period Mismatch Detected
**What it means**: ADP and Paycom data cover different time periods

**What to check**:
- Verify both files are from the same pay period
- Check date ranges in Report Info sheet
- Review Detail (Combined) sheet for date discrepancies

### Unusual Hour Ratios
**What it means**: Significant differences between ADP and Paycom totals

**What to check**:
- Verify both systems are complete
- Check for missing employees in one system
- Review hour type mappings

---

## 🛠️ Troubleshooting

| Issue | Solution |
|-------|----------|
| Script won't run | Run `chmod +x launch.sh` (macOS/Linux) |
| Python not found | Install Python 3.8+ from python.org |
| PyQt5 error | Use tkinter version: `python run_gui.py` |
| Report fails | Check file formats match requirements |
| GUI freezes | Wait for process to complete (uses threading) |

---

## 📁 File Requirements

### ADP File Must Have:
- `Job title` column
- `Shift` column
- `Unnamed: 1` (hour type codes)
- `Unnamed: 12` (hours)

### Paycom File Must Have:
- `Job Titles Desc` column
- `Shift Desc` column
- `Typedesc` (hour types)
- `Hours/Units` (hours)
- `Register Type` = "EARN"

### Official Summary (Optional):
- Sheet named "SUMMARY"
- Row 2: Headers
- Job titles with shift designations

---

## 🎯 Best Practices

1. **Verify file formats** before running
2. **Check dates** to ensure matching periods
3. **Review Report Info** sheet first
4. **Check warnings** if any appear
5. **Compare totals** against known values
6. **Save reports** with descriptive names

---

## 💡 Pro Tips

- **Batch similar files** - Name output files with dates/periods
- **Review Detail sheet** - Good for auditing individual records
- **Use comparison mode** - Helps identify data quality issues
- **Check FTE totals** - Should align with staffing expectations
- **Monitor warnings** - Addresses data quality proactively

---

## 🔗 More Information

- **Full Documentation**: See [`README.md`](README.md)
- **GUI Comparison**: See [`GUI_COMPARISON.md`](GUI_COMPARISON.md)
- **Implementation Details**: See [`IMPLEMENTATION_GUIDE.md`](IMPLEMENTATION_GUIDE.md)
- **Deployment Info**: See [`DEPLOYMENT_SUMMARY.md`](DEPLOYMENT_SUMMARY.md)

---

## 📞 Need Help?

1. Check error message in popup dialog
2. Review troubleshooting section above
3. Verify file formats match requirements
4. Check terminal output for detailed errors

---

*Quick Reference v2.0 | Updated: January 18, 2025*