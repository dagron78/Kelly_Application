"""
Tests for input validation functions.
"""
import pytest
from pathlib import Path
import tempfile
import pandas as pd
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from build_hours_report import (
    validate_excel_file,
    validate_adp_columns,
    validate_paycom_columns,
    validate_output_path,
    FileValidationError,
    ColumnMappingError,
)


class TestValidateExcelFile:
    """Tests for Excel file validation."""
    
    def test_missing_file(self):
        """Test validation fails for non-existent file."""
        is_valid, errors = validate_excel_file(Path("/nonexistent/path/file.xlsx"), "Test")
        assert not is_valid
        assert len(errors) == 1
        assert "not found" in errors[0].lower()
    
    def test_wrong_extension_txt(self, tmp_path):
        """Test validation fails for .txt file."""
        txt_file = tmp_path / "test.txt"
        txt_file.write_text("not an excel file")
        is_valid, errors = validate_excel_file(txt_file, "Test")
        assert not is_valid
        assert "excel" in errors[0].lower() or ".xlsx" in errors[0].lower()
    
    def test_wrong_extension_csv(self, tmp_path):
        """Test validation fails for .csv file."""
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("a,b,c\n1,2,3")
        is_valid, errors = validate_excel_file(csv_file, "Test")
        assert not is_valid
    
    def test_valid_xlsx_file(self, temp_adp_file):
        """Test validation passes for valid .xlsx file."""
        is_valid, errors = validate_excel_file(temp_adp_file, "ADP")
        assert is_valid
        assert len(errors) == 0
    
    def test_empty_file(self, empty_excel_file):
        """Test validation fails for empty Excel file."""
        is_valid, errors = validate_excel_file(empty_excel_file, "Test")
        assert not is_valid
        assert "empty" in errors[0].lower()
    
    def test_file_type_in_error_message(self):
        """Test that file type is included in error message."""
        is_valid, errors = validate_excel_file(Path("/fake/path.xlsx"), "CustomType")
        assert not is_valid
        assert "CustomType" in errors[0]


class TestValidateAdpColumns:
    """Tests for ADP column validation."""
    
    def test_valid_adp_columns(self, temp_adp_file):
        """Test validation passes for file with correct ADP columns."""
        is_valid, errors = validate_adp_columns(temp_adp_file)
        assert is_valid
        assert len(errors) == 0
    
    def test_missing_columns(self, temp_invalid_file):
        """Test validation fails when required columns are missing."""
        is_valid, errors = validate_adp_columns(temp_invalid_file)
        assert not is_valid
        assert len(errors) >= 1
        assert "missing" in errors[0].lower()
    
    def test_error_includes_found_columns(self, temp_invalid_file):
        """Test that error message includes what columns were found."""
        is_valid, errors = validate_adp_columns(temp_invalid_file)
        assert not is_valid
        # Should have at least 2 errors: missing columns and found columns
        assert len(errors) >= 2
        assert "found columns" in errors[1].lower()


class TestValidatePaycomColumns:
    """Tests for Paycom column validation."""
    
    def test_valid_paycom_columns(self, temp_paycom_file):
        """Test validation passes for file with correct Paycom columns."""
        is_valid, errors = validate_paycom_columns(temp_paycom_file)
        assert is_valid
        assert len(errors) == 0
    
    def test_missing_columns(self, temp_invalid_file):
        """Test validation fails when required columns are missing."""
        is_valid, errors = validate_paycom_columns(temp_invalid_file)
        assert not is_valid
        assert "missing" in errors[0].lower()
    
    def test_partial_columns(self, tmp_path):
        """Test validation fails when only some columns present."""
        partial_data = pd.DataFrame({
            "Job Titles Desc": ["Driver"],
            "Shift Desc": ["1st Shift"],
            # Missing: Typedesc, Hours/Units, Register Type
        })
        file_path = tmp_path / "partial.xlsx"
        partial_data.to_excel(file_path, index=False)
        
        is_valid, errors = validate_paycom_columns(file_path)
        assert not is_valid


class TestValidateOutputPath:
    """Tests for output path validation."""
    
    def test_valid_existing_directory(self, temp_output_dir):
        """Test validation passes for path in existing directory."""
        output_path = temp_output_dir / "output.xlsx"
        is_valid, errors = validate_output_path(output_path)
        assert is_valid
        assert len(errors) == 0
    
    def test_creates_missing_directory(self, tmp_path):
        """Test that missing directories are created."""
        output_path = tmp_path / "new_dir" / "nested" / "output.xlsx"
        is_valid, errors = validate_output_path(output_path)
        assert is_valid
        assert output_path.parent.exists()
    
    def test_existing_file_writable(self, temp_output_dir):
        """Test validation passes for existing writable file."""
        output_path = temp_output_dir / "existing.xlsx"
        output_path.write_text("test")  # Create the file
        
        is_valid, errors = validate_output_path(output_path)
        assert is_valid


class TestExceptionClasses:
    """Tests for custom exception classes."""
    
    def test_file_validation_error(self):
        """Test FileValidationError can be raised and caught."""
        with pytest.raises(FileValidationError):
            raise FileValidationError("Test error")
    
    def test_column_mapping_error(self):
        """Test ColumnMappingError can be raised and caught."""
        with pytest.raises(ColumnMappingError):
            raise ColumnMappingError("Missing columns")
    
    def test_exception_inheritance(self):
        """Test that custom exceptions inherit from base."""
        from build_hours_report import PayrollReportError
        
        assert issubclass(FileValidationError, PayrollReportError)
        assert issubclass(ColumnMappingError, PayrollReportError)
    
    def test_exception_message(self):
        """Test that exception message is preserved."""
        msg = "Custom error message"
        try:
            raise FileValidationError(msg)
        except FileValidationError as e:
            assert str(e) == msg
