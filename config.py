"""
Configuration management for Payroll Report Builder.

This module provides centralized configuration using dataclasses,
with support for loading from JSON files.
"""
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Dict, Any
import json


@dataclass
class ColumnMapping:
    """Column name mappings for data files."""
    
    # ADP columns
    adp_job_title: str = "Job title"
    adp_shift: str = "Shift"
    adp_hour_type: str = "Unnamed: 1"
    adp_hours: str = "Unnamed: 12"
    
    # Paycom columns
    paycom_job_title: str = "Job Titles Desc"
    paycom_shift: str = "Shift Desc"
    paycom_hour_type: str = "Typedesc"
    paycom_hours: str = "Hours/Units"
    paycom_register_type: str = "Register Type"
    
    def get_adp_columns(self) -> dict:
        """Get ADP column mapping as dict."""
        return {
            self.adp_job_title: "Job Title",
            self.adp_shift: "Shift",
            self.adp_hour_type: "Hour Type",
            self.adp_hours: "Hours",
        }
    
    def get_paycom_columns(self) -> dict:
        """Get Paycom column mapping as dict."""
        return {
            self.paycom_job_title: "Job Title",
            self.paycom_shift: "Shift",
            self.paycom_hour_type: "Hour Type",
            self.paycom_hours: "Hours",
            self.paycom_register_type: "RegisterType",
        }
    
    def get_required_adp_columns(self) -> set:
        """Get set of required ADP column names."""
        return {
            self.adp_job_title,
            self.adp_shift,
            self.adp_hour_type,
            self.adp_hours,
        }
    
    def get_required_paycom_columns(self) -> set:
        """Get set of required Paycom column names."""
        return {
            self.paycom_job_title,
            self.paycom_shift,
            self.paycom_hour_type,
            self.paycom_hours,
            self.paycom_register_type,
        }


@dataclass
class HourTypeMapping:
    """Mapping of hour type codes to canonical names."""
    
    mapping: Dict[str, str] = field(default_factory=lambda: {
        # Regular
        "r": "Regular",
        "reg": "Regular",
        "regular": "Regular",
        # Overtime
        "ot": "OT",
        "overtime": "OT",
        # Holiday
        "hol": "HOL",
        "holiday": "HOL",
        # PTO
        "pto": "PTO",
        "pd7": "PTO",
        "paid time off": "PTO",
        # Sick
        "sick": "Sick",
        "sick leave": "Sick",
        # EO Worked
        "eo worked": "EO Worked",
        "eo": "EO Worked",
        "eoe": "EO Worked",
        "worked eo holiday": "EO Worked",
    })
    
    def get(self, key: str, default: str = None) -> str:
        """
        Get canonical hour type for a given key.
        
        Args:
            key: Hour type code or name
            default: Default value if not found
        
        Returns:
            Canonical hour type name
        """
        if key is None:
            return default
        normalized = str(key).lower().strip()
        return self.mapping.get(normalized, default or key)
    
    def add_mapping(self, key: str, value: str):
        """Add a new mapping."""
        self.mapping[key.lower().strip()] = value


@dataclass 
class ReportConfig:
    """Configuration for a specific report generation run."""
    
    adp_path: Optional[Path] = None
    paycom_path: Optional[Path] = None
    output_path: Optional[Path] = None
    official_path: Optional[Path] = None
    fte_denominator: float = 2080.0
    adp_start_date: Optional[str] = None
    adp_end_date: Optional[str] = None
    paycom_start_date: Optional[str] = None
    paycom_end_date: Optional[str] = None
    verbose: bool = False


@dataclass
class AppConfig:
    """Main application configuration."""
    
    columns: ColumnMapping = field(default_factory=ColumnMapping)
    hour_types: HourTypeMapping = field(default_factory=HourTypeMapping)
    default_fte_denominator: float = 2080.0
    default_output_dir: str = "Reports"
    log_to_file: bool = True
    log_level: str = "INFO"
    log_dir: str = "Reports/logs"
    
    @classmethod
    def load(cls, config_path: Path = None) -> "AppConfig":
        """
        Load configuration from file or use defaults.
        
        Args:
            config_path: Path to config.json file
        
        Returns:
            AppConfig instance
        """
        config = cls()
        
        if config_path is None:
            # Look for config.json in current directory and script directory
            possible_paths = [
                Path("config.json"),
                Path(__file__).parent / "config.json",
            ]
            for path in possible_paths:
                if path.exists():
                    config_path = path
                    break
        
        if config_path and config_path.exists():
            try:
                with open(config_path) as f:
                    data = json.load(f)
                
                # Load simple values
                if "default_fte_denominator" in data:
                    config.default_fte_denominator = float(data["default_fte_denominator"])
                if "default_output_dir" in data:
                    config.default_output_dir = data["default_output_dir"]
                if "log_to_file" in data:
                    config.log_to_file = bool(data["log_to_file"])
                if "log_level" in data:
                    config.log_level = data["log_level"]
                if "log_dir" in data:
                    config.log_dir = data["log_dir"]
                
                # Load column mappings
                if "columns" in data:
                    cols = data["columns"]
                    if "adp" in cols:
                        adp = cols["adp"]
                        if "job_title" in adp:
                            config.columns.adp_job_title = adp["job_title"]
                        if "shift" in adp:
                            config.columns.adp_shift = adp["shift"]
                        if "hour_type" in adp:
                            config.columns.adp_hour_type = adp["hour_type"]
                        if "hours" in adp:
                            config.columns.adp_hours = adp["hours"]
                    
                    if "paycom" in cols:
                        paycom = cols["paycom"]
                        if "job_title" in paycom:
                            config.columns.paycom_job_title = paycom["job_title"]
                        if "shift" in paycom:
                            config.columns.paycom_shift = paycom["shift"]
                        if "hour_type" in paycom:
                            config.columns.paycom_hour_type = paycom["hour_type"]
                        if "hours" in paycom:
                            config.columns.paycom_hours = paycom["hours"]
                        if "register_type" in paycom:
                            config.columns.paycom_register_type = paycom["register_type"]
                
                # Load hour type mappings
                if "hour_type_mapping" in data:
                    for key, value in data["hour_type_mapping"].items():
                        config.hour_types.add_mapping(key, value)
                
            except Exception as e:
                print(f"Warning: Error loading config from {config_path}: {e}")
                print("Using default configuration.")
        
        return config
    
    def save(self, config_path: Path):
        """
        Save configuration to file.
        
        Args:
            config_path: Path to save config.json
        """
        data = {
            "default_fte_denominator": self.default_fte_denominator,
            "default_output_dir": self.default_output_dir,
            "log_to_file": self.log_to_file,
            "log_level": self.log_level,
            "log_dir": self.log_dir,
            "columns": {
                "adp": {
                    "job_title": self.columns.adp_job_title,
                    "shift": self.columns.adp_shift,
                    "hour_type": self.columns.adp_hour_type,
                    "hours": self.columns.adp_hours,
                },
                "paycom": {
                    "job_title": self.columns.paycom_job_title,
                    "shift": self.columns.paycom_shift,
                    "hour_type": self.columns.paycom_hour_type,
                    "hours": self.columns.paycom_hours,
                    "register_type": self.columns.paycom_register_type,
                }
            },
            "hour_type_mapping": self.hour_types.mapping,
        }
        
        with open(config_path, 'w') as f:
            json.dump(data, f, indent=2)


# Global config instance (lazy loaded)
_config: Optional[AppConfig] = None


def get_config() -> AppConfig:
    """
    Get the application configuration (singleton).
    
    Returns:
        AppConfig instance
    """
    global _config
    if _config is None:
        _config = AppConfig.load()
    return _config


def reload_config(config_path: Path = None) -> AppConfig:
    """
    Reload configuration from file.
    
    Args:
        config_path: Optional path to config file
    
    Returns:
        Reloaded AppConfig instance
    """
    global _config
    _config = AppConfig.load(config_path)
    return _config
