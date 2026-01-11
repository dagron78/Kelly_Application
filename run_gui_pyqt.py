#!/usr/bin/env python3
"""
PyQt5 GUI for Payroll Hours Report Builder
Professional version with modern styling
"""

import os
import sys
import subprocess
import threading
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QCheckBox, QProgressBar,
    QFileDialog, QMessageBox, QDialog, QTextEdit, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont, QIcon


class ProgressDialog(QDialog):
    """Custom modal progress dialog with modern styling"""
    
    def __init__(self, parent=None, title="Processing", message="Please wait..."):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setFixedSize(500, 220)
        self.setWindowFlags(Qt.Dialog | Qt.CustomizeWindowHint | Qt.WindowTitleHint)
        
        # Apply modern styling
        self.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLabel {
                color: #2c3e50;
            }
            QProgressBar {
                border: 2px solid #3498db;
                border-radius: 5px;
                text-align: center;
                background-color: #ecf0f1;
            }
            QProgressBar::chunk {
                background-color: #3498db;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 30, 40, 30)
        
        # Icon label
        self.icon_label = QLabel("⚙️")
        self.icon_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(36)
        self.icon_label.setFont(font)
        layout.addWidget(self.icon_label)
        
        # Message label
        self.message_label = QLabel(message)
        self.message_label.setAlignment(Qt.AlignCenter)
        self.message_label.setWordWrap(True)
        font = QFont()
        font.setPointSize(12)
        font.setBold(True)
        self.message_label.setFont(font)
        layout.addWidget(self.message_label)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(0)  # Indeterminate mode
        self.progress_bar.setTextVisible(False)
        layout.addWidget(self.progress_bar)
        
        # Detail label
        self.detail_label = QLabel("")
        self.detail_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(9)
        self.detail_label.setFont(font)
        self.detail_label.setStyleSheet("color: gray;")
        layout.addWidget(self.detail_label)
        
        self.setLayout(layout)
        
        # Center on parent
        if parent:
            parent_geo = parent.geometry()
            x = parent_geo.x() + (parent_geo.width() - self.width()) // 2
            y = parent_geo.y() + (parent_geo.height() - self.height()) // 2
            self.move(x, y)
    
    def update_message(self, message):
        """Update message text"""
        self.message_label.setText(message)
    
    def update_detail(self, detail):
        """Update detail text"""
        self.detail_label.setText(detail)


class ResultDialog(QDialog):
    """Custom result dialog with styled output"""
    
    def __init__(self, parent=None, success=True, title="", message="", details=""):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumSize(550, 350)
        
        # Styling
        self.setStyleSheet("""
            QDialog {
                background-color: white;
            }
            QLabel {
                color: #2c3e50;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px 30px;
                border-radius: 5px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QTextEdit {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                padding: 10px;
                background-color: #f8f9fa;
            }
        """)
        
        layout = QVBoxLayout()
        layout.setSpacing(20)
        layout.setContentsMargins(40, 30, 40, 30)
        
        # Icon
        icon_label = QLabel("✅" if success else "❌")
        icon_label.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(48)
        icon_label.setFont(font)
        layout.addWidget(icon_label)
        
        # Message
        msg_label = QLabel(message)
        msg_label.setAlignment(Qt.AlignCenter)
        msg_label.setWordWrap(True)
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        msg_label.setFont(font)
        if not success:
            msg_label.setStyleSheet("color: #e74c3c;")
        layout.addWidget(msg_label)
        
        # Details if provided
        if details:
            details_box = QTextEdit()
            details_box.setPlainText(details)
            details_box.setReadOnly(True)
            details_box.setMaximumHeight(150)
            font = QFont("Courier")
            font.setPointSize(10)
            details_box.setFont(font)
            layout.addWidget(details_box)
        
        # OK button
        button_layout = QHBoxLayout()
        button_layout.addStretch()
        ok_button = QPushButton("OK")
        ok_button.setFixedWidth(120)
        ok_button.clicked.connect(self.accept)
        button_layout.addWidget(ok_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        self.setLayout(layout)
        
        # Center on parent
        if parent:
            parent_geo = parent.geometry()
            x = parent_geo.x() + (parent_geo.width() - self.width()) // 2
            y = parent_geo.y() + (parent_geo.height() - self.height()) // 2
            self.move(x, y)


class ReportGeneratorThread(QThread):
    """Worker thread for report generation"""
    
    update_progress = pyqtSignal(str, str)  # message, detail
    finished_success = pyqtSignal(str)  # success message
    finished_error = pyqtSignal(str, str)  # error message, details
    
    def __init__(self, adp_path, paycom_path, output_path, fte_denominator, 
                 official_path=None, adp_start=None, adp_end=None, 
                 paycom_start=None, paycom_end=None):
        super().__init__()
        self.adp_path = adp_path
        self.paycom_path = paycom_path
        self.output_path = output_path
        self.fte_denominator = fte_denominator
        self.official_path = official_path
        self.adp_start = adp_start
        self.adp_end = adp_end
        self.paycom_start = paycom_start
        self.paycom_end = paycom_end
    
    def run(self):
        try:
            # Create output directory
            self.update_progress.emit("Creating output directory...", "")
            out_dir = os.path.dirname(self.output_path)
            if out_dir and not os.path.exists(out_dir):
                os.makedirs(out_dir, exist_ok=True)
            
            # Get absolute path to build script
            script_dir = os.path.dirname(os.path.abspath(__file__))
            build_script = os.path.join(script_dir, "build_hours_report.py")
            
            # Build command
            self.update_progress.emit("Loading and processing files...", "This may take a few moments...")
            cmd = [
                sys.executable, build_script,
                "--adp", self.adp_path,
                "--paycom", self.paycom_path,
                "--out", self.output_path,
                "--fte-denominator", self.fte_denominator
            ]
            
            if self.official_path:
                cmd.extend(["--official", self.official_path])
            
            # Add date filter parameters if provided
            if self.adp_start:
                cmd.extend(["--adp-start", self.adp_start])
            if self.adp_end:
                cmd.extend(["--adp-end", self.adp_end])
            if self.paycom_start:
                cmd.extend(["--paycom-start", self.paycom_start])
            if self.paycom_end:
                cmd.extend(["--paycom-end", self.paycom_end])
            
            # Debug: print command
            print(f"DEBUG: Running command: {' '.join(cmd)}")
            
            # Generate report
            self.update_progress.emit("Generating Excel report...", "Creating worksheets and formatting...")
            result = subprocess.run(cmd, check=True, capture_output=True, text=True, cwd=script_dir)
            
            print(f"DEBUG: Command completed successfully")
            print(f"DEBUG: stdout: {result.stdout[:200] if result.stdout else 'None'}")
            
            # Success
            output_file = os.path.basename(self.output_path)
            details = f"Report saved to:\n{self.output_path}\n\nSheets included:\n• SUMMARY\n• Detail (Combined)\n• Summary by Job-Shift-Type\n• Pivot (Structured Chart)\n• FTE by Job-Shift"
            if self.official_path:
                details += "\n• Comparison vs Official"
            
            self.finished_success.emit(details)
            
        except subprocess.CalledProcessError as e:
            print(f"DEBUG: subprocess.CalledProcessError caught")
            print(f"DEBUG: return code: {e.returncode}")
            print(f"DEBUG: stderr: {e.stderr[:500] if e.stderr else 'None'}")
            print(f"DEBUG: stdout: {e.stdout[:500] if e.stdout else 'None'}")
            
            error_msg = "An error occurred while generating the report."
            error_details = ""
            if e.stderr:
                error_details = e.stderr
            elif e.stdout:
                error_details = e.stdout
            else:
                error_details = f"Command failed with exit code {e.returncode}\n\nCommand:\n{' '.join(e.cmd)}\n\nPlease ensure:\n1. Input files exist\n2. Files are not open in Excel\n3. You have write permissions to the output folder"
            
            if not error_details.strip():
                error_details = f"Command exited with code {e.returncode} but provided no error message.\n\nThis usually means:\n- Missing input files\n- Invalid file format\n- Permission issues\n\nCommand:\n{' '.join(e.cmd)}"
            
            self.finished_error.emit(error_msg, error_details)
        except Exception as e:
            print(f"DEBUG: Exception caught: {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            
            error_msg = "An unexpected error occurred."
            error_details = f"{type(e).__name__}: {str(e)}\n\n"
            if hasattr(e, 'args') and e.args:
                error_details += f"Details: {', '.join(str(arg) for arg in e.args)}"
            
            if not error_details.strip() or error_details == ": \n\n":
                error_details = "Unknown error occurred. Please check:\n1. Your input files exist\n2. Files are valid Excel files\n3. You have write permissions\n\nCheck the terminal for more details."
            
            self.finished_error.emit(error_msg, error_details)


class ReportBuilderGUI(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Payroll Hours Report Builder")
        self.setGeometry(100, 100, 800, 700)
        
        self.processing = False
        self.progress_dialog = None
        self.worker_thread = None
        
        # Apply application styling
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f6fa;
            }
            QLabel {
                color: #2c3e50;
            }
            QLineEdit {
                padding: 8px;
                border: 2px solid #bdc3c7;
                border-radius: 5px;
                background-color: white;
                color: #2c3e50;
                font-size: 11px;
                min-height: 20px;
            }
            QLineEdit:focus {
                border-color: #3498db;
            }
            QLineEdit::placeholder {
                color: #95a5a6;
            }
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-size: 12px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
            QPushButton:disabled {
                background-color: #95a5a6;
            }
            QCheckBox {
                color: #2c3e50;
                font-size: 11px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
            }
        """)
        
        self.init_ui()
    
    def init_ui(self):
        """Initialize user interface"""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout()
        main_layout.setSpacing(15)
        main_layout.setContentsMargins(30, 30, 30, 30)
        
        # Title
        title = QLabel("Payroll Hours Report Builder")
        title.setAlignment(Qt.AlignCenter)
        font = QFont()
        font.setPointSize(20)
        font.setBold(True)
        title.setFont(font)
        title.setStyleSheet("color: #2c3e50; margin-bottom: 20px;")
        main_layout.addWidget(title)
        
        # Section 1: ADP File
        main_layout.addWidget(self.create_section_label("1. ADP Export File"))
        adp_layout = QHBoxLayout()
        self.adp_path = QLineEdit()
        self.adp_path.setPlaceholderText("Select ADP export file...")
        adp_layout.addWidget(self.adp_path, 4)
        adp_button = QPushButton("Browse...")
        adp_button.clicked.connect(self.browse_adp)
        adp_layout.addWidget(adp_button, 1)
        main_layout.addLayout(adp_layout)
        
        # Section 2: Paycom File
        main_layout.addWidget(self.create_section_label("2. Paycom Export File"))
        paycom_layout = QHBoxLayout()
        self.paycom_path = QLineEdit()
        self.paycom_path.setPlaceholderText("Select Paycom export file...")
        paycom_layout.addWidget(self.paycom_path, 4)
        paycom_button = QPushButton("Browse...")
        paycom_button.clicked.connect(self.browse_paycom)
        paycom_layout.addWidget(paycom_button, 1)
        main_layout.addLayout(paycom_layout)
        
        # Section 3: Output File
        main_layout.addWidget(self.create_section_label("3. Output Report File"))
        output_layout = QHBoxLayout()
        self.output_path = QLineEdit("Reports/Payroll_Hours_Report.xlsx")
        self.output_path.setPlaceholderText("Output file path...")
        output_layout.addWidget(self.output_path, 4)
        output_button = QPushButton("Save As...")
        output_button.clicked.connect(self.browse_output)
        output_layout.addWidget(output_button, 1)
        main_layout.addLayout(output_layout)
        
        # Section 4: Optional Comparison
        main_layout.addWidget(self.create_section_label("4. Optional: Compare with Official Summary"))
        self.use_official = QCheckBox("Enable comparison")
        self.use_official.stateChanged.connect(self.toggle_official)
        main_layout.addWidget(self.use_official)
        
        official_layout = QHBoxLayout()
        self.official_path = QLineEdit()
        self.official_path.setPlaceholderText("Select official summary file...")
        self.official_path.setEnabled(False)
        official_layout.addWidget(self.official_path, 4)
        self.official_button = QPushButton("Browse...")
        self.official_button.clicked.connect(self.browse_official)
        self.official_button.setEnabled(False)
        official_layout.addWidget(self.official_button, 1)
        main_layout.addLayout(official_layout)
        
        # Section 5: FTE Calculation
        main_layout.addWidget(self.create_section_label("5. FTE Calculation"))
        fte_layout = QHBoxLayout()
        fte_layout.addWidget(QLabel("Hours per year:"))
        self.fte_denominator = QLineEdit("2080")
        self.fte_denominator.setMaximumWidth(100)
        fte_layout.addWidget(self.fte_denominator)
        fte_layout.addWidget(QLabel("(default: 2080)"))
        fte_layout.addStretch()
        main_layout.addLayout(fte_layout)
        
        # Section 6: Date Filtering (Optional)
        main_layout.addWidget(self.create_section_label("6. Date Filtering (Optional)"))
        
        # Enable date filtering checkbox
        self.use_date_filter = QCheckBox("Enable date filtering")
        self.use_date_filter.stateChanged.connect(self.toggle_date_filter)
        main_layout.addWidget(self.use_date_filter)
        
        # Date filter container
        date_filter_container = QWidget()
        date_filter_layout = QHBoxLayout()
        date_filter_layout.setContentsMargins(0, 0, 0, 0)
        
        # ADP Date Range
        adp_date_group = QVBoxLayout()
        adp_date_group.addWidget(QLabel("ADP Date Range:"))
        adp_date_row = QHBoxLayout()
        self.adp_start_date = QLineEdit()
        self.adp_start_date.setPlaceholderText("Start (YYYY-MM-DD)")
        self.adp_start_date.setMaximumWidth(130)
        adp_date_row.addWidget(self.adp_start_date)
        adp_date_row.addWidget(QLabel("to"))
        self.adp_end_date = QLineEdit()
        self.adp_end_date.setPlaceholderText("End (YYYY-MM-DD)")
        self.adp_end_date.setMaximumWidth(130)
        adp_date_row.addWidget(self.adp_end_date)
        adp_date_row.addStretch()
        adp_date_group.addLayout(adp_date_row)
        date_filter_layout.addLayout(adp_date_group)
        
        date_filter_layout.addSpacing(30)
        
        # Paycom Date Range
        paycom_date_group = QVBoxLayout()
        paycom_date_group.addWidget(QLabel("Paycom Date Range:"))
        paycom_date_row = QHBoxLayout()
        self.paycom_start_date = QLineEdit()
        self.paycom_start_date.setPlaceholderText("Start (YYYY-MM-DD)")
        self.paycom_start_date.setMaximumWidth(130)
        paycom_date_row.addWidget(self.paycom_start_date)
        paycom_date_row.addWidget(QLabel("to"))
        self.paycom_end_date = QLineEdit()
        self.paycom_end_date.setPlaceholderText("End (YYYY-MM-DD)")
        self.paycom_end_date.setMaximumWidth(130)
        paycom_date_row.addWidget(self.paycom_end_date)
        paycom_date_row.addStretch()
        paycom_date_group.addLayout(paycom_date_row)
        date_filter_layout.addLayout(paycom_date_group)
        
        date_filter_layout.addStretch()
        date_filter_container.setLayout(date_filter_layout)
        self.date_filter_widget = date_filter_container
        self.date_filter_widget.setEnabled(False)
        main_layout.addWidget(self.date_filter_widget)
        
        # Status label
        self.status_label = QLabel("Ready to generate report")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("color: gray; font-size: 11px; margin-top: 20px;")
        main_layout.addWidget(self.status_label)
        
        # Generate button
        self.generate_button = QPushButton("Generate Report")
        self.generate_button.setFixedHeight(45)
        font = QFont()
        font.setPointSize(13)
        font.setBold(True)
        self.generate_button.setFont(font)
        self.generate_button.clicked.connect(self.generate_report)
        main_layout.addWidget(self.generate_button)
        
        # Action buttons (hidden initially)
        action_layout = QHBoxLayout()
        action_layout.setSpacing(10)
        self.open_report_button = QPushButton("📂 Open Report")
        self.open_report_button.clicked.connect(self.open_report)
        self.open_folder_button = QPushButton("📁 Open Folder")
        self.open_folder_button.clicked.connect(self.open_folder)
        action_layout.addStretch()
        action_layout.addWidget(self.open_report_button)
        action_layout.addWidget(self.open_folder_button)
        action_layout.addStretch()
        self.action_widget = QWidget()
        self.action_widget.setLayout(action_layout)
        self.action_widget.hide()
        main_layout.addWidget(self.action_widget)
        
        main_layout.addStretch()
        central_widget.setLayout(main_layout)
    
    def create_section_label(self, text):
        """Create a styled section label"""
        label = QLabel(text)
        font = QFont()
        font.setPointSize(12)
        font.setBold(True)
        label.setFont(font)
        label.setStyleSheet("color: #34495e; margin-top: 15px; margin-bottom: 5px;")
        return label
    
    def browse_adp(self):
        """Browse for ADP file"""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select ADP Export File",
            os.path.expanduser("~/Downloads"),
            "Excel files (*.xlsx *.xls);;All files (*.*)"
        )
        print(f"DEBUG: ADP file selected: {filename}")
        if filename:
            self.adp_path.setText(filename)
            print(f"DEBUG: ADP path set to: {self.adp_path.text()}")
    
    def browse_paycom(self):
        """Browse for Paycom file"""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select Paycom Export File",
            os.path.expanduser("~/Downloads"),
            "Excel files (*.xlsx *.xls);;All files (*.*)"
        )
        print(f"DEBUG: Paycom file selected: {filename}")
        if filename:
            self.paycom_path.setText(filename)
            print(f"DEBUG: Paycom path set to: {self.paycom_path.text()}")
    
    def browse_output(self):
        """Browse for output file"""
        filename, _ = QFileDialog.getSaveFileName(
            self,
            "Save Report As",
            "Reports/Payroll_Hours_Report.xlsx",
            "Excel files (*.xlsx);;All files (*.*)"
        )
        print(f"DEBUG: Output file selected: {filename}")
        if filename:
            self.output_path.setText(filename)
            print(f"DEBUG: Output path set to: {self.output_path.text()}")
    
    def browse_official(self):
        """Browse for official summary file"""
        filename, _ = QFileDialog.getOpenFileName(
            self,
            "Select Official Summary File",
            os.path.expanduser("~/Downloads"),
            "Excel files (*.xlsx *.xls);;All files (*.*)"
        )
        if filename:
            self.official_path.setText(filename)
    
    def toggle_official(self):
        """Toggle official comparison option"""
        enabled = self.use_official.isChecked()
        self.official_path.setEnabled(enabled)
        self.official_button.setEnabled(enabled)
        if not enabled:
            self.official_path.clear()
    
    def toggle_date_filter(self):
        """Toggle date filtering option"""
        enabled = self.use_date_filter.isChecked()
        self.date_filter_widget.setEnabled(enabled)
        if not enabled:
            self.adp_start_date.clear()
            self.adp_end_date.clear()
            self.paycom_start_date.clear()
            self.paycom_end_date.clear()
    
    def validate_inputs(self):
        """Validate user inputs"""
        if not self.adp_path.text():
            QMessageBox.critical(self, "Missing Input", "Please select an ADP export file.")
            return False
        if not os.path.exists(self.adp_path.text()):
            QMessageBox.critical(self, "File Not Found", f"ADP file not found:\n{self.adp_path.text()}")
            return False
        if not self.paycom_path.text():
            QMessageBox.critical(self, "Missing Input", "Please select a Paycom export file.")
            return False
        if not os.path.exists(self.paycom_path.text()):
            QMessageBox.critical(self, "File Not Found", f"Paycom file not found:\n{self.paycom_path.text()}")
            return False
        if not self.output_path.text():
            QMessageBox.critical(self, "Missing Input", "Please specify an output file path.")
            return False
        if self.use_official.isChecked() and not self.official_path.text():
            QMessageBox.critical(self, "Missing Input", "Please select an official summary file.")
            return False
        if self.use_official.isChecked() and not os.path.exists(self.official_path.text()):
            QMessageBox.critical(self, "File Not Found", f"Official file not found:\n{self.official_path.text()}")
            return False
        try:
            fte = float(self.fte_denominator.text())
            if fte <= 0:
                raise ValueError()
        except ValueError:
            QMessageBox.critical(self, "Invalid Input", "FTE denominator must be a positive number.")
            return False
        return True
    
    def generate_report(self):
        """Start report generation"""
        if self.processing:
            return
        if not self.validate_inputs():
            return
        
        self.processing = True
        self.generate_button.setEnabled(False)
        self.status_label.setText("Processing...")
        self.status_label.setStyleSheet("color: #3498db; font-size: 11px;")
        self.action_widget.hide()
        
        # Show progress dialog
        self.progress_dialog = ProgressDialog(
            self,
            title="Generating Report",
            message="Initializing report generation..."
        )
        self.progress_dialog.show()
        
        # Create and start worker thread
        official = self.official_path.text() if self.use_official.isChecked() else None
        
        # Get date filter values if enabled
        adp_start = None
        adp_end = None
        paycom_start = None
        paycom_end = None
        
        if self.use_date_filter.isChecked():
            adp_start = self.adp_start_date.text() or None
            adp_end = self.adp_end_date.text() or None
            paycom_start = self.paycom_start_date.text() or None
            paycom_end = self.paycom_end_date.text() or None
        
        self.worker_thread = ReportGeneratorThread(
            self.adp_path.text(),
            self.paycom_path.text(),
            self.output_path.text(),
            self.fte_denominator.text(),
            official,
            adp_start,
            adp_end,
            paycom_start,
            paycom_end
        )
        self.worker_thread.update_progress.connect(self.on_progress_update)
        self.worker_thread.finished_success.connect(self.on_success)
        self.worker_thread.finished_error.connect(self.on_error)
        self.worker_thread.start()
    
    def on_progress_update(self, message, detail):
        """Handle progress updates"""
        if self.progress_dialog:
            self.progress_dialog.update_message(message)
            self.progress_dialog.update_detail(detail)
    
    def on_success(self, details):
        """Handle successful completion"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        
        output_file = os.path.basename(self.output_path.text())
        dialog = ResultDialog(
            self,
            success=True,
            title="Report Generated Successfully",
            message=f"Report '{output_file}' has been created!",
            details=details
        )
        dialog.exec_()
        
        self.status_label.setText("✓ Report generated successfully!")
        self.status_label.setStyleSheet("color: #27ae60; font-size: 11px;")
        self.action_widget.show()
        
        self.processing = False
        self.generate_button.setEnabled(True)
    
    def on_error(self, message, details):
        """Handle error"""
        if self.progress_dialog:
            self.progress_dialog.close()
            self.progress_dialog = None
        
        dialog = ResultDialog(
            self,
            success=False,
            title="Report Generation Failed",
            message=message,
            details=details
        )
        dialog.exec_()
        
        self.status_label.setText("✗ Error generating report")
        self.status_label.setStyleSheet("color: #e74c3c; font-size: 11px;")
        
        self.processing = False
        self.generate_button.setEnabled(True)
    
    def open_report(self):
        """Open the generated report"""
        filepath = self.output_path.text()
        if os.path.exists(filepath):
            if sys.platform == 'darwin':
                subprocess.run(['open', filepath])
            elif sys.platform == 'win32':
                os.startfile(filepath)
            else:
                subprocess.run(['xdg-open', filepath])
    
    def open_folder(self):
        """Open the report folder"""
        filepath = self.output_path.text()
        folder = os.path.dirname(os.path.abspath(filepath))
        if sys.platform == 'darwin':
            subprocess.run(['open', folder])
        elif sys.platform == 'win32':
            os.startfile(folder)
        else:
            subprocess.run(['xdg-open', folder])


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Payroll Hours Report Builder")
    window = ReportBuilderGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()