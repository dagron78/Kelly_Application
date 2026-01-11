"""
Pytest fixtures for Payroll Report Builder tests.
"""
import pytest
import pandas as pd
import numpy as np
from pathlib import Path
import tempfile
import sys

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))


@pytest.fixture
def sample_adp_data():
    """Sample ADP data for testing."""
    return pd.DataFrame({
        "Job title": ["Driver", "Operator", "Manager", "Driver", "Operator"],
        "Shift": ["Shift 1", "Shift 2", "1st Shift", "Shift 1", "Shift 2"],
        "Unnamed: 1": ["R", "OT", "PTO", "HOL", "R"],
        "Unnamed: 12": [40.0, 8.5, 16.0, 8.0, 40.0]
    })


@pytest.fixture
def sample_paycom_data():
    """Sample Paycom data for testing."""
    return pd.DataFrame({
        "Job Titles Desc": ["Driver", "Operator", "Manager"],
        "Shift Desc": ["1st Shift", "2nd Shift", "1st Shift"],
        "Typedesc": ["Regular", "Overtime", "PTO"],
        "Hours/Units": [40.0, 5.0, 8.0],
        "Register Type": ["EARN", "EARN", "EARN"]
    })


@pytest.fixture
def temp_adp_file(sample_adp_data):
    """Create a temporary ADP Excel file for testing."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        sample_adp_data.to_excel(f.name, index=False)
        yield Path(f.name)
    # Cleanup after test
    try:
        Path(f.name).unlink()
    except:
        pass


@pytest.fixture
def temp_paycom_file(sample_paycom_data):
    """Create a temporary Paycom Excel file for testing."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        sample_paycom_data.to_excel(f.name, index=False)
        yield Path(f.name)
    # Cleanup after test
    try:
        Path(f.name).unlink()
    except:
        pass


@pytest.fixture
def invalid_columns_data():
    """DataFrame with wrong columns for testing validation."""
    return pd.DataFrame({
        "Wrong Column 1": [1, 2, 3],
        "Wrong Column 2": ["a", "b", "c"],
        "Another Wrong": [10.0, 20.0, 30.0]
    })


@pytest.fixture
def temp_invalid_file(invalid_columns_data):
    """Create a temporary Excel file with wrong columns."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        invalid_columns_data.to_excel(f.name, index=False)
        yield Path(f.name)
    # Cleanup after test
    try:
        Path(f.name).unlink()
    except:
        pass


@pytest.fixture
def temp_output_dir():
    """Create a temporary directory for output files."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def empty_excel_file():
    """Create a temporary empty Excel file."""
    with tempfile.NamedTemporaryFile(suffix=".xlsx", delete=False) as f:
        pd.DataFrame().to_excel(f.name, index=False)
        yield Path(f.name)
    try:
        Path(f.name).unlink()
    except:
        pass
