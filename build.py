import os
import subprocess
import sys

from PIL import Image


def create_ico():
    if os.path.exists('archive.png'):
        try:
            img = Image.open('archive.png')
            img.save('archive.ico', format='ICO', sizes=[(256, 256)])
            print("Created archive.ico")
            return 'archive.ico'
        except Exception as e:
            print(f"Failed to create ico: {e}")
            return None
    return None

def build():
    icon_file = create_ico()
    
    cmd = [
        'pyinstaller',
        '--noconfirm',
        '--onefile',
        '--windowed',
        '--name', 'SmartExtractor',
        '--add-data', 'archive.png;.',
        '--add-data', 'config.ini;.',
        '--add-data', 'THIRD_PARTY_NOTICES.txt;.',
        '--add-data', '7zip;7zip',
        '--hidden-import', 'PySide6.QtCore',
        '--hidden-import', 'PySide6.QtGui',
        '--hidden-import', 'PySide6.QtWidgets',
        '--hidden-import', 'send2trash',
        'smart_extractor.py'
    ]
    
    if icon_file:
        cmd.extend(['--icon', icon_file])
        
    print("Running PyInstaller...")
    subprocess.check_call(cmd)
    print("Build complete. Check 'dist' folder.")

if __name__ == '__main__':
    build()
