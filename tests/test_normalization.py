"""
Tests for data normalization functions.
"""
import pytest
import numpy as np
import pandas as pd
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from build_hours_report import (
    normalize_shift,
    canonical_hour_type,
    clean_job_title,
    ordinal
)


class TestOrdinal:
    """Tests for ordinal number conversion."""
    
    def test_first(self):
        assert ordinal(1) == "1st"
    
    def test_second(self):
        assert ordinal(2) == "2nd"
    
    def test_third(self):
        assert ordinal(3) == "3rd"
    
    def test_fourth(self):
        assert ordinal(4) == "4th"
    
    def test_fifth_through_ninth(self):
        assert ordinal(5) == "5th"
        assert ordinal(6) == "6th"
        assert ordinal(7) == "7th"
        assert ordinal(8) == "8th"
        assert ordinal(9) == "9th"
    
    def test_tenth(self):
        assert ordinal(10) == "10th"
    
    def test_eleventh_through_thirteenth(self):
        """These are special cases (11th, 12th, 13th not 11st, 12nd, 13rd)."""
        assert ordinal(11) == "11th"
        assert ordinal(12) == "12th"
        assert ordinal(13) == "13th"
    
    def test_twenty_first(self):
        assert ordinal(21) == "21st"
    
    def test_twenty_second(self):
        assert ordinal(22) == "22nd"
    
    def test_twenty_third(self):
        assert ordinal(23) == "23rd"
    
    def test_twenty_fourth(self):
        assert ordinal(24) == "24th"
    
    def test_hundredth(self):
        assert ordinal(100) == "100th"
    
    def test_hundred_first(self):
        assert ordinal(101) == "101st"


class TestNormalizeShift:
    """Tests for shift label normalization."""
    
    def test_shift_1_to_1st_shift(self):
        assert normalize_shift("Shift 1") == "1st Shift"
    
    def test_shift_2_to_2nd_shift(self):
        assert normalize_shift("Shift 2") == "2nd Shift"
    
    def test_shift_3_to_3rd_shift(self):
        assert normalize_shift("Shift 3") == "3rd Shift"
    
    def test_shift_4_to_4th_shift(self):
        assert normalize_shift("Shift 4") == "4th Shift"
    
    def test_already_normalized_1st(self):
        assert normalize_shift("1st Shift") == "1st Shift"
    
    def test_already_normalized_2nd(self):
        assert normalize_shift("2nd Shift") == "2nd Shift"
    
    def test_already_normalized_3rd(self):
        assert normalize_shift("3rd Shift") == "3rd Shift"
    
    def test_shift_with_odd_suffix(self):
        assert normalize_shift("1st Shift Odd") == "1st Shift Odd"
    
    def test_shift_number_with_odd(self):
        assert normalize_shift("Shift 1 Odd") == "1st Shift Odd"
    
    def test_nan_handling(self):
        assert pd.isna(normalize_shift(np.nan))
    
    def test_none_handling(self):
        assert pd.isna(normalize_shift(None))
    
    def test_unknown_format_preserved(self):
        assert normalize_shift("Day Shift") == "Day Shift"
        assert normalize_shift("Night") == "Night"
        assert normalize_shift("Swing") == "Swing"
    
    def test_case_insensitive(self):
        assert normalize_shift("SHIFT 1") == "1st Shift"
        assert normalize_shift("shift 2") == "2nd Shift"
    
    def test_whitespace_handling(self):
        assert normalize_shift("  Shift 1  ") == "1st Shift"


class TestCanonicalHourType:
    """Tests for hour type normalization."""
    
    # Regular hours tests
    def test_regular_uppercase_r(self):
        assert canonical_hour_type("R") == "Regular"
    
    def test_regular_lowercase_r(self):
        assert canonical_hour_type("r") == "Regular"
    
    def test_regular_reg(self):
        assert canonical_hour_type("Reg") == "Regular"
    
    def test_regular_full_word(self):
        assert canonical_hour_type("Regular") == "Regular"
    
    # Overtime tests
    def test_overtime_ot(self):
        assert canonical_hour_type("OT") == "OT"
    
    def test_overtime_lowercase(self):
        assert canonical_hour_type("ot") == "OT"
    
    def test_overtime_full_word(self):
        assert canonical_hour_type("Overtime") == "OT"
    
    # Holiday tests
    def test_holiday_hol(self):
        assert canonical_hour_type("HOL") == "HOL"
    
    def test_holiday_full_word(self):
        assert canonical_hour_type("Holiday") == "HOL"
    
    # PTO tests
    def test_pto_uppercase(self):
        assert canonical_hour_type("PTO") == "PTO"
    
    def test_pto_pd7(self):
        assert canonical_hour_type("PD7") == "PTO"
    
    def test_pto_full_phrase(self):
        assert canonical_hour_type("Paid Time Off") == "PTO"
    
    # Sick tests
    def test_sick(self):
        assert canonical_hour_type("Sick") == "Sick"
    
    def test_sick_leave(self):
        assert canonical_hour_type("Sick Leave") == "Sick"
    
    # EO Worked tests
    def test_eo_worked(self):
        assert canonical_hour_type("EO Worked") == "EO Worked"
    
    def test_eo_short(self):
        assert canonical_hour_type("EO") == "EO Worked"
    
    def test_eoe(self):
        assert canonical_hour_type("EOE") == "EO Worked"
    
    def test_worked_eo_holiday(self):
        assert canonical_hour_type("Worked EO Holiday") == "EO Worked"
    
    # Unknown types
    def test_unknown_type_preserved(self):
        assert canonical_hour_type("Custom Type") == "Custom Type"
        assert canonical_hour_type("Bonus") == "Bonus"
    
    # NaN handling
    def test_nan_handling(self):
        assert pd.isna(canonical_hour_type(np.nan))
    
    # Whitespace handling
    def test_whitespace_trimmed(self):
        assert canonical_hour_type("  R  ") == "Regular"
        assert canonical_hour_type("  OT  ") == "OT"


class TestCleanJobTitle:
    """Tests for job title cleaning."""
    
    def test_collapse_multiple_spaces(self):
        assert clean_job_title("Driver  System  Operator") == "Driver System Operator"
    
    def test_collapse_tabs(self):
        assert clean_job_title("Driver\tOperator") == "Driver Operator"
    
    def test_strip_leading_trailing(self):
        assert clean_job_title("  Driver  ") == "Driver"
    
    def test_mixed_whitespace(self):
        assert clean_job_title("  Driver   System    Operator  ") == "Driver System Operator"
    
    def test_nan_handling(self):
        assert pd.isna(clean_job_title(np.nan))
    
    def test_none_handling(self):
        assert pd.isna(clean_job_title(None))
    
    def test_normal_title_unchanged(self):
        assert clean_job_title("Manager") == "Manager"
        assert clean_job_title("Senior Engineer") == "Senior Engineer"
    
    def test_newlines_handled(self):
        assert clean_job_title("Driver\nOperator") == "Driver Operator"
