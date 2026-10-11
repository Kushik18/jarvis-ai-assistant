"""
JARVIS Silent Launcher
This script runs JARVIS without a console window.
Use pythonw to run this: pythonw launcher.pyw
"""

import subprocess
import sys
import os

# Get the directory where this script is located
script_dir = os.path.dirname(os.path.abspath(__file__))
main_script = os.path.join(script_dir, "main.py")
venv_python = os.path.join(script_dir, "venv", "Scripts", "pythonw.exe")

# Check if venv exists, otherwise use system pythonw
if os.path.exists(venv_python):
    python_exe = venv_python
else:
    python_exe = "pythonw"

# Launch JARVIS
subprocess.Popen([python_exe, main_script], 
                 cwd=script_dir,
                 creationflags=subprocess.CREATE_NO_WINDOW)
