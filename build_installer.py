import os
import shutil
import subprocess
import sys


def find_iscc():
    # Common paths for Inno Setup Compiler
    paths = [
        r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
        r"C:\Program Files\Inno Setup 6\ISCC.exe",
        r"C:\Program Files (x86)\Inno Setup 5\ISCC.exe",
        r"C:\Program Files\Inno Setup 5\ISCC.exe"
    ]
    for p in paths:
        if os.path.exists(p):
            return p
    
    # Check PATH
    try:
        subprocess.check_call(['ISCC', '/?'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return 'ISCC'
    except:
        pass
        
    return None

def build_installer():
    # 1. Build the executable
    print("Building executable...")
    try:
        subprocess.check_call([sys.executable, 'build.py'])
    except subprocess.CalledProcessError:
        print("Failed to build executable.")
        return

    # 2. Check for Inno Setup
    iscc_path = find_iscc()
    if not iscc_path:
        print("\n" + "="*60)
        print("WARNING: Inno Setup Compiler (ISCC.exe) not found!")
        print("To create the installer, please install Inno Setup from:")
        print("https://jrsoftware.org/isdl.php")
        print("After installing, run this script again.")
        print("="*60 + "\n")
        return

    # 3. Run Inno Setup
    print(f"Found Inno Setup at: {iscc_path}")
    print("Creating installer...")
    
    try:
        subprocess.check_call([iscc_path, 'setup.iss'])
        print("\nInstaller created successfully!")
        print("Check 'SmartExtractorInstaller.exe' in this folder.")
    except subprocess.CalledProcessError as e:
        print(f"Failed to create installer: {e}")

if __name__ == '__main__':
    build_installer()
