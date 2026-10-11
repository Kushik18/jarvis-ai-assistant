"""
JARVIS Startup Setup Script
Run this once to add JARVIS to Windows startup.
"""

import os
import sys
import shutil

def create_startup_shortcut():
    """Create a shortcut in Windows Startup folder."""
    
    # Get paths
    jarvis_dir = os.path.dirname(os.path.abspath(__file__))
    launcher_path = os.path.join(jarvis_dir, "launcher.pyw")
    
    # Windows Startup folder
    startup_folder = os.path.join(
        os.environ["APPDATA"],
        "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )
    
    # Create VBS script to make shortcut (Windows native way)
    shortcut_path = os.path.join(startup_folder, "JARVIS.lnk")
    
    # Use PowerShell to create shortcut
    ps_command = f'''
    $WshShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WshShell.CreateShortcut("{shortcut_path}")
    $Shortcut.TargetPath = "pythonw"
    $Shortcut.Arguments = '"{launcher_path}"'
    $Shortcut.WorkingDirectory = "{jarvis_dir}"
    $Shortcut.Description = "JARVIS AI Assistant"
    $Shortcut.Save()
    '''
    
    try:
        import subprocess
        result = subprocess.run(
            ["powershell", "-Command", ps_command],
            capture_output=True,
            text=True
        )
        
        if result.returncode == 0:
            print("=" * 50)
            print("  JARVIS Startup Setup Complete!")
            print("=" * 50)
            print()
            print(f"Shortcut created at:")
            print(f"  {shortcut_path}")
            print()
            print("JARVIS will now start automatically when Windows boots.")
            print("Say 'Hey Jarvis' or press 'J' at any time to activate!")
            print()
            print("To remove from startup, delete the shortcut from:")
            print(f"  {startup_folder}")
        else:
            print(f"Error: {result.stderr}")
            
    except Exception as e:
        print(f"Error creating shortcut: {e}")
        print()
        print("Manual setup:")
        print(f"1. Press Win+R, type: shell:startup")
        print(f"2. Create a shortcut to: {launcher_path}")


def remove_startup_shortcut():
    """Remove JARVIS from Windows startup."""
    startup_folder = os.path.join(
        os.environ["APPDATA"],
        "Microsoft", "Windows", "Start Menu", "Programs", "Startup"
    )
    shortcut_path = os.path.join(startup_folder, "JARVIS.lnk")
    
    if os.path.exists(shortcut_path):
        os.remove(shortcut_path)
        print("JARVIS removed from Windows startup.")
    else:
        print("JARVIS is not in Windows startup.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--remove":
        remove_startup_shortcut()
    else:
        create_startup_shortcut()
