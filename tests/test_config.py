"""
Tests for configuration module.
"""
import pytest
import json
from pathlib import Path
import tempfile
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import (
    AppConfig,
    ColumnMapping,
    HourTypeMapping,
    ReportConfig,
    get_config,
    reload_config,
)


class TestColumnMapping:
    """Tests for ColumnMapping dataclass."""
    
    def test_default_adp_columns(self):
        """Test default ADP column names."""
        mapping = ColumnMapping()
        assert mapping.adp_job_title == "Job title"
        assert mapping.adp_shift == "Shift"
        assert mapping.adp_hour_type == "Unnamed: 1"
        assert mapping.adp_hours == "Unnamed: 12"
    
    def test_default_paycom_columns(self):
        """Test default Paycom column names."""
        mapping = ColumnMapping()
        assert mapping.paycom_job_title == "Job Titles Desc"
        assert mapping.paycom_shift == "Shift Desc"
        assert mapping.paycom_hour_type == "Typedesc"
        assert mapping.paycom_hours == "Hours/Units"
        assert mapping.paycom_register_type == "Register Type"
    
    def test_get_adp_columns(self):
        """Test get_adp_columns returns correct dict."""
        mapping = ColumnMapping()
        cols = mapping.get_adp_columns()
        assert cols["Job title"] == "Job Title"
        assert cols["Shift"] == "Shift"
    
    def test_get_paycom_columns(self):
        """Test get_paycom_columns returns correct dict."""
        mapping = ColumnMapping()
        cols = mapping.get_paycom_columns()
        assert cols["Job Titles Desc"] == "Job Title"
        assert cols["Register Type"] == "RegisterType"
    
    def test_get_required_adp_columns(self):
        """Test get_required_adp_columns returns set."""
        mapping = ColumnMapping()
        required = mapping.get_required_adp_columns()
        assert "Job title" in required
        assert "Shift" in required
        assert len(required) == 4
    
    def test_get_required_paycom_columns(self):
        """Test get_required_paycom_columns returns set."""
        mapping = ColumnMapping()
        required = mapping.get_required_paycom_columns()
        assert "Job Titles Desc" in required
        assert "Register Type" in required
        assert len(required) == 5


class TestHourTypeMapping:
    """Tests for HourTypeMapping dataclass."""
    
    def test_default_mappings(self):
        """Test default hour type mappings exist."""
        mapping = HourTypeMapping()
        assert mapping.get("r") == "Regular"
        assert mapping.get("ot") == "OT"
        assert mapping.get("hol") == "HOL"
    
    def test_case_insensitive(self):
        """Test lookup is case insensitive."""
        mapping = HourTypeMapping()
        assert mapping.get("R") == "Regular"
        assert mapping.get("OT") == "OT"
        assert mapping.get("Overtime") == "OT"
    
    def test_whitespace_trimmed(self):
        """Test whitespace is trimmed."""
        mapping = HourTypeMapping()
        assert mapping.get("  r  ") == "Regular"
        assert mapping.get("\tot\n") == "OT"
    
    def test_unknown_returns_default(self):
        """Test unknown type returns default or original."""
        mapping = HourTypeMapping()
        assert mapping.get("Unknown") == "Unknown"
        assert mapping.get("Custom", "default") == "default"
    
    def test_none_returns_default(self):
        """Test None input returns default."""
        mapping = HourTypeMapping()
        assert mapping.get(None, "default") == "default"
    
    def test_add_mapping(self):
        """Test adding new mapping."""
        mapping = HourTypeMapping()
        mapping.add_mapping("CUSTOM", "Custom Type")
        assert mapping.get("custom") == "Custom Type"


class TestReportConfig:
    """Tests for ReportConfig dataclass."""
    
    def test_default_values(self):
        """Test default configuration values."""
        config = ReportConfig()
        assert config.adp_path is None
        assert config.paycom_path is None
        assert config.fte_denominator == 2080.0
        assert config.verbose is False
    
    def test_custom_values(self):
        """Test setting custom values."""
        config = ReportConfig(
            adp_path=Path("/path/to/adp.xlsx"),
            fte_denominator=2088.0,
            verbose=True
        )
        assert config.adp_path == Path("/path/to/adp.xlsx")
        assert config.fte_denominator == 2088.0
        assert config.verbose is True


class TestAppConfig:
    """Tests for AppConfig dataclass."""
    
    def test_default_values(self):
        """Test default application configuration."""
        config = AppConfig()
        assert config.default_fte_denominator == 2080.0
        assert config.default_output_dir == "Reports"
        assert config.log_to_file is True
        assert config.log_level == "INFO"
    
    def test_load_no_file(self):
        """Test loading when no config file exists."""
        # Load with non-existent path
        config = AppConfig.load(Path("/nonexistent/config.json"))
        # Should return defaults
        assert config.default_fte_denominator == 2080.0
    
    def test_load_from_file(self, tmp_path):
        """Test loading from actual config file."""
        config_data = {
            "default_fte_denominator": 2088.0,
            "default_output_dir": "CustomReports",
            "log_to_file": False,
        }
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = AppConfig.load(config_file)
        assert config.default_fte_denominator == 2088.0
        assert config.default_output_dir == "CustomReports"
        assert config.log_to_file is False
    
    def test_load_with_column_mappings(self, tmp_path):
        """Test loading custom column mappings."""
        config_data = {
            "columns": {
                "adp": {
                    "job_title": "Custom Job Title",
                    "shift": "Custom Shift",
                }
            }
        }
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = AppConfig.load(config_file)
        assert config.columns.adp_job_title == "Custom Job Title"
        assert config.columns.adp_shift == "Custom Shift"
    
    def test_load_with_hour_type_mappings(self, tmp_path):
        """Test loading custom hour type mappings."""
        config_data = {
            "hour_type_mapping": {
                "custom": "Custom Type"
            }
        }
        config_file = tmp_path / "config.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        config = AppConfig.load(config_file)
        assert config.hour_types.get("custom") == "Custom Type"
    
    def test_save_and_reload(self, tmp_path):
        """Test saving and reloading configuration."""
        config = AppConfig()
        config.default_fte_denominator = 2100.0
        config.log_to_file = False
        
        config_file = tmp_path / "saved_config.json"
        config.save(config_file)
        
        # Reload and verify
        loaded = AppConfig.load(config_file)
        assert loaded.default_fte_denominator == 2100.0
        assert loaded.log_to_file is False
    
    def test_invalid_json_uses_defaults(self, tmp_path):
        """Test that invalid JSON falls back to defaults."""
        config_file = tmp_path / "invalid.json"
        config_file.write_text("{ invalid json }")
        
        config = AppConfig.load(config_file)
        assert config.default_fte_denominator == 2080.0  # Default


class TestGetConfig:
    """Tests for get_config singleton."""
    
    def test_returns_app_config(self):
        """Test get_config returns AppConfig instance."""
        config = get_config()
        assert isinstance(config, AppConfig)
    
    def test_singleton_same_instance(self):
        """Test get_config returns same instance."""
        config1 = get_config()
        config2 = get_config()
        assert config1 is config2


class TestReloadConfig:
    """Tests for reload_config function."""
    
    def test_reload_changes_config(self, tmp_path):
        """Test that reload_config updates the singleton."""
        # Create custom config
        config_data = {"default_fte_denominator": 9999.0}
        config_file = tmp_path / "reload_test.json"
        with open(config_file, 'w') as f:
            json.dump(config_data, f)
        
        # Reload with custom config
        config = reload_config(config_file)
        assert config.default_fte_denominator == 9999.0
