#!/usr/bin/env python3
"""
GUI for Payroll Hours Report Builder
"""

import os
import sys
import subprocess
import threading
from pathlib import Path

os.environ['TK_SILENCE_DEPRECATION'] = '1'

import tkinter as tk
from tkinter import filedialog, messagebox, ttk


class ProgressDialog:
    """Custom modal progress dialog with professional styling"""
    
    def __init__(self, parent, title="Processing", message="Please wait..."):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.geometry("450x180")
        self.dialog.resizable(False, False)
        
        # Make it modal
        self.dialog.transient(parent)
        self.dialog.grab_set()
        
        # Center on parent window
        self.dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 450) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 180) // 2
        self.dialog.geometry(f"+{x}+{y}")
        
        # Main frame with padding
        main_frame = ttk.Frame(self.dialog, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Icon/Status label
        self.status_icon = ttk.Label(main_frame, text="⚙️", font=('', 32))
        self.status_icon.pack(pady=(0, 15))
        
        # Message label
        self.message_label = ttk.Label(
            main_frame, 
            text=message, 
            font=('', 12),
            wraplength=380,
            justify=tk.CENTER
        )
        self.message_label.pack(pady=(0, 20))
        
        # Progress bar
        self.progress = ttk.Progressbar(
            main_frame, 
            mode='indeterminate', 
            length=380
        )
        self.progress.pack(pady=(0, 10))
        self.progress.start(10)
        
        # Detail label for additional info
        self.detail_label = ttk.Label(
            main_frame,
            text="",
            font=('', 9),
            foreground='gray'
        )
        self.detail_label.pack()
        
        # Prevent closing with X button
        self.dialog.protocol("WM_DELETE_WINDOW", lambda: None)
    
    def update_message(self, message):
        """Thread-safe message update"""
        self.dialog.after(0, lambda: self.message_label.config(text=message))
    
    def update_detail(self, detail):
        """Thread-safe detail update"""
        self.dialog.after(0, lambda: self.detail_label.config(text=detail))
    
    def close(self):
        """Close the dialog"""
        self.progress.stop()
        self.dialog.grab_release()
        self.dialog.destroy()


class ResultDialog:
    """Custom result dialog with formatted output"""
    
    @staticmethod
    def show_success(parent, title, message, details=None):
        """Show success dialog with green checkmark"""
        dialog = tk.Toplevel(parent)
        dialog.title(title)
        dialog.geometry("500x300")
        dialog.resizable(False, False)
        dialog.transient(parent)
        dialog.grab_set()
        
        # Center on parent
        dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 500) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 300) // 2
        dialog.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(dialog, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Success icon
        ttk.Label(main_frame, text="✅", font=('', 48)).pack(pady=(0, 20))
        
        # Message
        ttk.Label(
            main_frame,
            text=message,
            font=('', 13, 'bold'),
            justify=tk.CENTER
        ).pack(pady=(0, 15))
        
        # Details if provided
        if details:
            detail_frame = ttk.Frame(main_frame)
            detail_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
            
            detail_text = tk.Text(
                detail_frame,
                height=6,
                wrap=tk.WORD,
                font=('', 10),
                relief=tk.FLAT,
                background='#f0f0f0',
                padx=10,
                pady=10
            )
            detail_text.pack(fill=tk.BOTH, expand=True)
            detail_text.insert('1.0', details)
            detail_text.config(state='disabled')
        
        # OK button
        ttk.Button(
            main_frame,
            text="OK",
            command=dialog.destroy,
            width=15
        ).pack()
        
        dialog.focus_set()
    
    @staticmethod
    def show_error(parent, title, message, details=None):
        """Show error dialog with red X"""
        dialog = tk.Toplevel(parent)
        dialog.title(title)
        dialog.geometry("500x300")
        dialog.resizable(False, False)
        dialog.transient(parent)
        dialog.grab_set()
        
        # Center on parent
        dialog.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - 500) // 2
        y = parent.winfo_y() + (parent.winfo_height() - 300) // 2
        dialog.geometry(f"+{x}+{y}")
        
        main_frame = ttk.Frame(dialog, padding="30")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # Error icon
        ttk.Label(main_frame, text="❌", font=('', 48)).pack(pady=(0, 20))
        
        # Message
        ttk.Label(
            main_frame,
            text=message,
            font=('', 13, 'bold'),
            foreground='red',
            justify=tk.CENTER
        ).pack(pady=(0, 15))
        
        # Details if provided
        if details:
            detail_frame = ttk.Frame(main_frame)
            detail_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 20))
            
            scrollbar = ttk.Scrollbar(detail_frame)
            scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            detail_text = tk.Text(
                detail_frame,
                height=6,
                wrap=tk.WORD,
                font=('Courier', 9),
                relief=tk.FLAT,
                background='#fff5f5',
                padx=10,
                pady=10,
                yscrollcommand=scrollbar.set
            )
            detail_text.pack(fill=tk.BOTH, expand=True)
            detail_text.insert('1.0', details)
            detail_text.config(state='disabled')
            scrollbar.config(command=detail_text.yview)
        
        # OK button
        ttk.Button(
            main_frame,
            text="OK",
            command=dialog.destroy,
            width=15
        ).pack()
        
        dialog.focus_set()


class ReportBuilderGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Payroll Hours Report Builder")
        self.root.geometry("700x650")
        
        # Variables
        self.adp_path = tk.StringVar()
        self.paycom_path = tk.StringVar()
        self.output_path = tk.StringVar(value="Reports/Payroll_Hours_Report.xlsx")
        self.official_path = tk.StringVar()
        self.use_official = tk.BooleanVar(value=False)
        self.fte_denominator = tk.StringVar(value="2080")
        self.processing = False
        self.progress_dialog = None
        
        self.create_widgets()
        
    def create_widgets(self):
        # Create main frame with padding
        main = ttk.Frame(self.root, padding="20")
        main.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Title
        ttk.Label(main, text="Payroll Hours Report Builder", 
                 font=('', 18, 'bold')).grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        row = 1
        
        # ADP File
        ttk.Label(main, text="1. ADP Export File", 
                 font=('', 12, 'bold')).grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(10, 5))
        row += 1
        ttk.Entry(main, textvariable=self.adp_path, width=50).grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(main, text="Browse...", command=self.browse_adp).grid(row=row, column=2)
        
        # Paycom File
        row += 1
        ttk.Label(main, text="2. Paycom Export File", 
                 font=('', 12, 'bold')).grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(15, 5))
        row += 1
        ttk.Entry(main, textvariable=self.paycom_path, width=50).grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(main, text="Browse...", command=self.browse_paycom).grid(row=row, column=2)
        
        # Output File
        row += 1
        ttk.Label(main, text="3. Output Report File", 
                 font=('', 12, 'bold')).grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(15, 5))
        row += 1
        ttk.Entry(main, textvariable=self.output_path, width=50).grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 5))
        ttk.Button(main, text="Save As...", command=self.browse_output).grid(row=row, column=2)
        
        # Optional Comparison
        row += 1
        ttk.Label(main, text="4. Optional: Compare with Official Summary", 
                 font=('', 12, 'bold')).grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(15, 5))
        row += 1
        ttk.Checkbutton(main, text="Enable comparison", 
                       variable=self.use_official, 
                       command=self.toggle_official).grid(row=row, column=0, columnspan=3, sticky=tk.W)
        row += 1
        self.official_entry = ttk.Entry(main, textvariable=self.official_path, width=50, state='disabled')
        self.official_entry.grid(row=row, column=0, columnspan=2, sticky=(tk.W, tk.E), padx=(0, 5))
        self.official_button = ttk.Button(main, text="Browse...", command=self.browse_official, state='disabled')
        self.official_button.grid(row=row, column=2)
        
        # FTE Denominator
        row += 1
        ttk.Label(main, text="5. FTE Calculation", 
                 font=('', 12, 'bold')).grid(row=row, column=0, columnspan=3, sticky=tk.W, pady=(15, 5))
        row += 1
        fte_frame = ttk.Frame(main)
        fte_frame.grid(row=row, column=0, columnspan=3, sticky=tk.W)
        ttk.Label(fte_frame, text="Hours per year:").pack(side=tk.LEFT)
        ttk.Entry(fte_frame, textvariable=self.fte_denominator, width=10).pack(side=tk.LEFT, padx=5)
        ttk.Label(fte_frame, text="(default: 2080)").pack(side=tk.LEFT)
        
        # Status Label
        row += 1
        self.status_label = ttk.Label(main, text="Ready to generate report", font=('', 10), foreground='gray')
        self.status_label.grid(row=row, column=0, columnspan=3, pady=(20, 10))
        
        # Generate Button
        row += 1
        self.generate_button = ttk.Button(
            main, 
            text="Generate Report", 
            command=self.generate_report,
            width=30
        )
        self.generate_button.grid(row=row, column=0, columnspan=3, pady=(10, 0))
        
        # Action Buttons Frame (hidden initially)
        row += 1
        self.action_frame = ttk.Frame(main)
        self.action_frame.grid(row=row, column=0, columnspan=3, pady=(10, 0))
        self.action_frame.grid_remove()
        
        ttk.Button(self.action_frame, text="📂 Open Report", 
                  command=self.open_report).pack(side=tk.LEFT, padx=5)
        ttk.Button(self.action_frame, text="📁 Open Folder", 
                  command=self.open_folder).pack(side=tk.LEFT, padx=5)
        
        # Configure grid weights
        main.columnconfigure(0, weight=1)
        main.columnconfigure(1, weight=1)
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
    
    def browse_adp(self):
        filename = filedialog.askopenfilename(
            title="Select ADP Export File",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~/Downloads")
        )
        if filename:
            self.adp_path.set(filename)
    
    def browse_paycom(self):
        filename = filedialog.askopenfilename(
            title="Select Paycom Export File",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~/Downloads")
        )
        if filename:
            self.paycom_path.set(filename)
    
    def browse_output(self):
        filename = filedialog.asksaveasfilename(
            title="Save Report As",
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")],
            initialdir="Reports",
            initialfile="Payroll_Hours_Report.xlsx"
        )
        if filename:
            self.output_path.set(filename)
    
    def browse_official(self):
        filename = filedialog.askopenfilename(
            title="Select Official Summary File",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")],
            initialdir=os.path.expanduser("~/Downloads")
        )
        if filename:
            self.official_path.set(filename)
    
    def toggle_official(self):
        if self.use_official.get():
            self.official_entry.config(state='normal')
            self.official_button.config(state='normal')
        else:
            self.official_entry.config(state='disabled')
            self.official_button.config(state='disabled')
            self.official_path.set("")
    
    def validate_inputs(self):
        if not self.adp_path.get():
            messagebox.showerror("Missing Input", "Please select an ADP export file.")
            return False
        if not os.path.exists(self.adp_path.get()):
            messagebox.showerror("File Not Found", f"ADP file not found:\n{self.adp_path.get()}")
            return False
        if not self.paycom_path.get():
            messagebox.showerror("Missing Input", "Please select a Paycom export file.")
            return False
        if not os.path.exists(self.paycom_path.get()):
            messagebox.showerror("File Not Found", f"Paycom file not found:\n{self.paycom_path.get()}")
            return False
        if not self.output_path.get():
            messagebox.showerror("Missing Input", "Please specify an output file path.")
            return False
        if self.use_official.get() and not self.official_path.get():
            messagebox.showerror("Missing Input", "Please select an official summary file.")
            return False
        if self.use_official.get() and not os.path.exists(self.official_path.get()):
            messagebox.showerror("File Not Found", f"Official file not found:\n{self.official_path.get()}")
            return False
        try:
            fte = float(self.fte_denominator.get())
            if fte <= 0:
                raise ValueError()
        except ValueError:
            messagebox.showerror("Invalid Input", "FTE denominator must be a positive number.")
            return False
        return True
    
    def open_report(self):
        filepath = self.output_path.get()
        if os.path.exists(filepath):
            if sys.platform == 'darwin':
                subprocess.run(['open', filepath])
            elif sys.platform == 'win32':
                os.startfile(filepath)
            else:
                subprocess.run(['xdg-open', filepath])
    
    def open_folder(self):
        filepath = self.output_path.get()
        folder = os.path.dirname(os.path.abspath(filepath))
        if sys.platform == 'darwin':
            subprocess.run(['open', folder])
        elif sys.platform == 'win32':
            os.startfile(folder)
        else:
            subprocess.run(['xdg-open', folder])
    
    def generate_thread(self):
        try:
            # Update progress dialog
            if self.progress_dialog:
                self.progress_dialog.update_message("Creating output directory...")
            
            out_dir = os.path.dirname(self.output_path.get())
            if out_dir and not os.path.exists(out_dir):
                os.makedirs(out_dir, exist_ok=True)
            
            # Update progress dialog
            if self.progress_dialog:
                self.progress_dialog.update_message("Loading and processing files...")
                self.progress_dialog.update_detail("This may take a few moments...")
            
            # Get absolute path to build_hours_report.py
            script_dir = os.path.dirname(os.path.abspath(__file__))
            build_script = os.path.join(script_dir, "build_hours_report.py")
            
            cmd = [
                sys.executable, build_script,
                "--adp", self.adp_path.get(),
                "--paycom", self.paycom_path.get(),
                "--out", self.output_path.get(),
                "--fte-denominator", self.fte_denominator.get()
            ]
            
            if self.use_official.get() and self.official_path.get():
                cmd.extend(["--official", self.official_path.get()])
            
            # Update progress dialog
            if self.progress_dialog:
                self.progress_dialog.update_message("Generating Excel report...")
                self.progress_dialog.update_detail("Creating worksheets and formatting...")
            
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            
            # Close progress dialog
            if self.progress_dialog:
                self.root.after(0, self.progress_dialog.close)
                self.progress_dialog = None
            
            # Show success dialog
            output_file = os.path.basename(self.output_path.get())
            details = f"Report saved to:\n{self.output_path.get()}\n\nSheets included:\n• SUMMARY\n• Detail (Combined)\n• Summary by Job-Shift-Type\n• Pivot (Structured Chart)\n• FTE by Job-Shift"
            if self.use_official.get():
                details += "\n• Comparison vs Official"
            
            self.root.after(0, lambda: ResultDialog.show_success(
                self.root,
                "Report Generated Successfully",
                f"Report '{output_file}' has been created!",
                details
            ))
            
            # Update UI
            self.root.after(0, lambda: self.status_label.config(
                text="✓ Report generated successfully!",
                foreground='green'
            ))
            self.root.after(0, self.action_frame.grid)
            
        except subprocess.CalledProcessError as e:
            # Close progress dialog
            if self.progress_dialog:
                self.root.after(0, self.progress_dialog.close)
                self.progress_dialog = None
            
            error_details = e.stderr if e.stderr else str(e)
            self.root.after(0, lambda: ResultDialog.show_error(
                self.root,
                "Report Generation Failed",
                "An error occurred while generating the report.",
                error_details
            ))
            
            self.root.after(0, lambda: self.status_label.config(
                text="✗ Error generating report",
                foreground='red'
            ))
            
        except Exception as e:
            # Close progress dialog
            if self.progress_dialog:
                self.root.after(0, self.progress_dialog.close)
                self.progress_dialog = None
            
            self.root.after(0, lambda: ResultDialog.show_error(
                self.root,
                "Unexpected Error",
                "An unexpected error occurred.",
                str(e)
            ))
            
            self.root.after(0, lambda: self.status_label.config(
                text="✗ Unexpected error",
                foreground='red'
            ))
            
        finally:
            self.processing = False
            self.root.after(0, lambda: self.generate_button.config(state='normal'))
    
    def generate_report(self):
        if self.processing:
            return
        if not self.validate_inputs():
            return
        
        self.processing = True
        self.generate_button.config(state='disabled')
        self.status_label.config(text="Processing...", foreground='blue')
        self.action_frame.grid_remove()
        
        # Show progress dialog
        self.progress_dialog = ProgressDialog(
            self.root,
            title="Generating Report",
            message="Initializing report generation..."
        )
        
        # Start processing thread
        thread = threading.Thread(target=self.generate_thread, daemon=True)
        thread.start()


def main():
    root = tk.Tk()
    app = ReportBuilderGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()