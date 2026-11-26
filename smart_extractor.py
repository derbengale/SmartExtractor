import configparser
import ctypes
import os
import subprocess
import sys
import time
import winreg

from PySide6.QtCore import QSize, Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFont, QIcon
from PySide6.QtWidgets import (QApplication, QDialog, QInputDialog, QLabel,
                               QMainWindow, QMessageBox, QProgressBar,
                               QPushButton, QStyleFactory, QVBoxLayout,
                               QWidget)
from send2trash import send2trash

# Constants
if getattr(sys, 'frozen', False):
    # Running as compiled exe
    BUNDLE_DIR = sys._MEIPASS
else:
    # Running as script
    BUNDLE_DIR = os.path.dirname(os.path.abspath(__file__))

# User data (config.ini, passwords.txt) is stored in %LOCALAPPDATA% so it is
# never created next to the executable or installer.
USER_DATA_DIR = os.path.join(
    os.environ.get('LOCALAPPDATA', os.environ.get('APPDATA', os.path.expanduser('~'))),
    'SmartExtractor'
)

if not os.path.exists(USER_DATA_DIR):
    try:
        os.makedirs(USER_DATA_DIR)
    except:
        pass

CONFIG_FILE = os.path.join(USER_DATA_DIR, 'config.ini')
PASSWORDS_FILE = os.path.join(USER_DATA_DIR, 'passwords.txt')
ICON_FILE = os.path.join(BUNDLE_DIR, 'archive.png')
SUPPORTED_EXTENSIONS = ['.zip', '.7z', '.rar', '.tar', '.gz', '.bz2', '.xz']
APP_TITLE = "Smart Archive Extractor"

def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin()
    except:
        return False

class Config:
    def __init__(self):
        self.config = configparser.ConfigParser()
        if not os.path.exists(CONFIG_FILE):
            self.create_default()
        self.config.read(CONFIG_FILE)
    
    def create_default(self):
        content = """[General]
; Time in seconds to wait before auto-closing the window (0 = extract, open folder and close immediately)
delaytime = 0

; Whether file associations have been checked/registered (do not change manually)
defaults_checked = false

; Set to true to automatically save entered passwords to passwords.txt
autosave_passwords = false

; Set to true to move the archive to trash after successful extraction
move_to_trash_after_extraction = false

; Set to true to permanently delete the archive after successful extraction (overrides move_to_trash)
remove_permanently = true
"""
        try:
            with open(CONFIG_FILE, 'w') as f:
                f.write(content)
        except:
            pass

    def get(self, key, default=None):
        if 'General' not in self.config:
            return default
        return self.config['General'].get(key, default)

    def get_bool(self, key, default=False):
        if 'General' not in self.config:
            return default
        try:
            return self.config['General'].getboolean(key, fallback=default)
        except ValueError:
            return default
    
    def set(self, key, value):
        if 'General' not in self.config:
            self.config['General'] = {}
        self.config['General'][key] = str(value)
        self.save()
        
    def save(self):
        # Save while preserving comments
        if not os.path.exists(CONFIG_FILE):
            self.create_default()
            
        try:
            with open(CONFIG_FILE, 'r') as f:
                lines = f.readlines()
            
            new_lines = []
            current_section = None
            
            for line in lines:
                stripped = line.strip()
                if stripped.startswith('[') and stripped.endswith(']'):
                    current_section = stripped[1:-1]
                    new_lines.append(line)
                    continue
                
                if current_section == 'General' and '=' in line and not stripped.startswith(';'):
                    key, val = line.split('=', 1)
                    key = key.strip()
                    if key in self.config['General']:
                        new_lines.append(f"{key} = {self.config['General'][key]}\n")
                    else:
                        new_lines.append(line)
                else:
                    new_lines.append(line)
            
            with open(CONFIG_FILE, 'w') as f:
                f.writelines(new_lines)
        except:
            pass

class ExtractionWorker(QThread):
    progress = Signal(int)
    status = Signal(str)
    finished_extraction = Signal(str)
    error = Signal(str)
    password_required = Signal()

    def __init__(self, seven_zip_path, archive_path, password=None):
        super().__init__()
        self.seven_zip_path = seven_zip_path
        self.archive_path = archive_path
        self.password = password
        self.is_cancelled = False

    def run(self):
        folder_name = os.path.splitext(os.path.basename(self.archive_path))[0]
        output_dir = os.path.join(os.path.dirname(self.archive_path), folder_name)
        
        if not os.path.exists(output_dir):
            os.makedirs(output_dir)

        cmd = [
            self.seven_zip_path, 
            "x", 
            self.archive_path, 
            f"-o{output_dir}", 
            "-aos", # Skip existing files
            "-bsp1" # Enable progress output
        ]
        
        if self.password:
            cmd.append(f"-p{self.password}")

        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            
            process = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                text=True, 
                startupinfo=startupinfo,
                bufsize=1,
                universal_newlines=True
            )

            self.status.emit(f"Extracting to {folder_name}...")
            
            if process.stdout:
                while True:
                    if self.is_cancelled:
                        process.terminate()
                        return

                    line = process.stdout.readline()
                    if not line and process.poll() is not None:
                        break
                    if line:
                        line = line.strip()
                        if '%' in line:
                            parts = line.split()
                            for part in parts:
                                if '%' in part:
                                    try:
                                        percent = int(part.replace('%', ''))
                                        self.progress.emit(percent)
                                    except:
                                        pass

            rc = process.poll()
            if rc == 0:
                self.progress.emit(100)
                self.finished_extraction.emit(output_dir)
            else:
                err_msg = ""
                if process.stderr:
                    err_msg = process.stderr.read()
                
                if "Wrong password" in err_msg:
                    # This is hard to catch with 7z sometimes without pre-check, 
                    # but if it fails, we report error.
                    self.error.emit("Wrong password or extraction failed.")
                else:
                    self.error.emit(err_msg if err_msg else "Unknown error")

        except Exception as e:
            self.error.emit(str(e))

class ExtractorWindow(QMainWindow):
    def __init__(self, archive_path):
        super().__init__()
        self.archive_path = archive_path
        self.config = Config()
        self.seven_zip_path = self.find_7zip()
        self.output_dir = ""
        self.auto_close_timer = QTimer()
        self.auto_close_timer.timeout.connect(self.update_auto_close)
        self.remaining_ms = 0
        self.total_ms = 0
        self.candidate_passwords = []
        self.current_password_attempt = None
        self.trying_user_password = False
        
        self.setup_ui()
        
        if not self.seven_zip_path:
            QMessageBox.critical(self, "Error", "7-Zip not found! Please install 7-Zip.")
            QTimer.singleShot(0, self.close)
            return

        # Check associations
        if not self.config.get_bool('defaults_checked'):
            QTimer.singleShot(100, self.check_associations)
        else:
            QTimer.singleShot(100, self.start_extraction)

    def find_7zip(self):
        # Look for bundled 7-Zip first (7za.exe is the bundled standalone console version)
        for name in ('7z.exe', '7za.exe'):
            bundled_path = os.path.join(BUNDLE_DIR, '7zip', name)
            if os.path.exists(bundled_path):
                return bundled_path
            
        # Fallback to system paths (just in case)
        paths = [
            r"C:\Program Files\7-Zip\7z.exe",
            r"C:\Program Files (x86)\7-Zip\7z.exe"
        ]
        for p in paths:
            if os.path.exists(p):
                return p
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\7-Zip") as key:
                path, _ = winreg.QueryValueEx(key, "Path")
                exe_path = os.path.join(path, "7z.exe")
                if os.path.exists(exe_path):
                    return exe_path
        except:
            pass
        return None

    def show_about(self):
        QMessageBox.about(self, "About", 
            f"{APP_TITLE}\n\n"
            "Credits to: mm5833\n"
            "Powered by 7-Zip and PySide6."
        )

    def setup_ui(self):
        self.setWindowTitle(APP_TITLE)
        self.setFixedSize(500, 250)
        
        if os.path.exists(ICON_FILE):
            self.setWindowIcon(QIcon(ICON_FILE))

        # Menu Bar
        menu_bar = self.menuBar()
        help_menu = menu_bar.addMenu("Help")
        about_action = help_menu.addAction("About")
        about_action.triggered.connect(self.show_about)

        # Central Widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # Status Label
        self.lbl_status = QLabel("Preparing...")
        self.lbl_status.setWordWrap(True)
        self.lbl_status.setAlignment(Qt.AlignCenter)
        self.lbl_status.setFont(QFont("Segoe UI", 10))
        layout.addWidget(self.lbl_status)

        # Progress Bar (Extraction)
        self.pb_extract = QProgressBar()
        self.pb_extract.setRange(0, 100)
        self.pb_extract.setValue(0)
        self.pb_extract.setTextVisible(True)
        layout.addWidget(self.pb_extract)

        # Progress Bar (Auto Close)
        self.pb_close = QProgressBar()
        self.pb_close.setRange(0, 10000)
        self.pb_close.setValue(0)
        self.pb_close.setTextVisible(False)
        self.pb_close.hide()
        layout.addWidget(self.pb_close)

        # Close Button
        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.on_manual_close)
        self.btn_close.setEnabled(False)
        layout.addWidget(self.btn_close)

        # Stylesheet
        self.setStyleSheet("""
            QMainWindow, QDialog, QMessageBox {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QLabel {
                color: #ffffff;
                font-weight: bold;
            }
            QProgressBar {
                border: 2px solid #555;
                border-radius: 5px;
                text-align: center;
                color: white;
                background-color: #3d3d3d;
            }
            QProgressBar::chunk {
                background-color: #007acc;
                width: 10px;
            }
            QPushButton {
                background-color: #0e639c;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #1177bb;
            }
            QPushButton:disabled {
                background-color: #444;
                color: #888;
            }
        """)

    def load_passwords(self):
        passwords = []
        if not os.path.exists(PASSWORDS_FILE):
            try:
                with open(PASSWORDS_FILE, 'w') as f:
                    f.write("# Password list for Smart Archive Extractor\n")
                    f.write("# Add one password per line\n")
                    f.write("123\n")
                    f.write("password\n")
                passwords = ["123", "password"]
            except:
                pass
        else:
            try:
                with open(PASSWORDS_FILE, 'r') as f:
                    for line in f:
                        line = line.strip()
                        if line and not line.startswith('#'):
                            passwords.append(line)
            except:
                pass
        return passwords

    def save_password(self, password):
        if not password: return
        try:
            # Check if already exists
            existing = self.load_passwords()
            if password in existing:
                return
                
            with open(PASSWORDS_FILE, 'a') as f:
                f.write(f"\n{password}")
        except:
            pass

    def check_associations(self):
        missing = []
        for ext in SUPPORTED_EXTENSIONS:
            if not self.is_associated(ext):
                missing.append(ext)
        
        if missing:
            reply = QMessageBox.question(
                self, 
                "File Associations", 
                f"Do you want to make {APP_TITLE} the default handler for {', '.join(missing)}?",
                QMessageBox.Yes | QMessageBox.No
            )
            
            if reply == QMessageBox.Yes:
                self.trigger_registration()
                self.config.set('defaults_checked', 'true')
            # If No, we don't set defaults_checked to true, so it asks again next time.
        else:
            self.config.set('defaults_checked', 'true')
            
        self.start_extraction()

    def is_associated(self, ext):
        # Simplified check
        try:
            with winreg.OpenKey(winreg.HKEY_CLASSES_ROOT, ext) as key:
                val, _ = winreg.QueryValueEx(key, "")
                # We can't easily know if it's US without a unique ProgID check, 
                # but let's assume if it's not our ProgID, it's not us.
                # However, reading default value of extension key usually points to ProgID.
                return val == "SmartExtractor.Archive"
        except:
            return False

    def trigger_registration(self):
        self.register_associations()

    def register_associations(self):
        # Register in HKCU to avoid admin requirement
        try:
            exe_path = sys.executable if getattr(sys, 'frozen', False) else sys.argv[0]
            prog_id = "SmartExtractor.Archive"
            
            # Use HKCU\Software\Classes
            key_base = winreg.HKEY_CURRENT_USER
            sub_base = r"Software\Classes"
            
            # Create ProgID
            with winreg.CreateKey(key_base, f"{sub_base}\\{prog_id}") as key:
                winreg.SetValue(key, "", winreg.REG_SZ, "Smart Archive")
                with winreg.CreateKey(key, "DefaultIcon") as icon_key:
                    winreg.SetValue(icon_key, "", winreg.REG_SZ, f"{exe_path},0")
                with winreg.CreateKey(key, r"shell\open\command") as cmd_key:
                    winreg.SetValue(cmd_key, "", winreg.REG_SZ, f'"{exe_path}" "%1"')

            # Associate extensions
            for ext in SUPPORTED_EXTENSIONS:
                with winreg.CreateKey(key_base, f"{sub_base}\\{ext}") as key:
                    winreg.SetValue(key, "", winreg.REG_SZ, prog_id)
            
            # Notify system
            ctypes.windll.shell32.SHChangeNotify(0x08000000, 0, 0, 0)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to register: {e}")

    def start_extraction(self):
        if not self.archive_path:
            self.lbl_status.setText("No file provided.")
            self.btn_close.setEnabled(True)
            return

        if self.is_encrypted(self.archive_path):
            # Try loaded passwords first
            self.candidate_passwords = self.load_passwords()
            if self.candidate_passwords:
                self.try_next_password()
            else:
                self.ask_user_password()
        else:
            self.run_extraction(None)

    def try_next_password(self):
        if self.candidate_passwords:
            pwd = self.candidate_passwords.pop(0)
            self.current_password_attempt = pwd
            self.lbl_status.setText(f"Trying saved password...")
            self.run_extraction(pwd)
        else:
            self.ask_user_password()

    def ask_user_password(self):
        password, ok = QInputDialog.getText(self, "Password Required", "Enter password for archive:", QInputDialog.Password)
        if ok and password:
            self.trying_user_password = True
            self.current_password_attempt = password
            self.run_extraction(password)
        else:
            self.lbl_status.setText("Extraction cancelled.")
            self.btn_close.setEnabled(True)

    def is_encrypted(self, filepath):
        cmd = [self.seven_zip_path, "l", "-slt", filepath]
        try:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            result = subprocess.run(cmd, capture_output=True, text=True, startupinfo=startupinfo)
            return "Encrypted = +" in result.stdout
        except:
            return False

    def run_extraction(self, password):
        self.worker = ExtractionWorker(self.seven_zip_path, self.archive_path, password)
        self.worker.progress.connect(self.pb_extract.setValue)
        self.worker.status.connect(self.lbl_status.setText)
        self.worker.finished_extraction.connect(self.on_extraction_complete)
        self.worker.error.connect(self.on_extraction_error)
        self.worker.start()

    def on_extraction_complete(self, output_dir):
        # Save password if successful and autosave is on
        if self.trying_user_password and self.config.get_bool('autosave_passwords'):
            self.save_password(self.current_password_attempt)

        self.output_dir = output_dir
        self.lbl_status.setText("Extraction Complete!")
        
        # Delete archive based on config
        try:
            if self.config.get_bool('remove_permanently'):
                os.remove(self.archive_path)
            elif self.config.get_bool('move_to_trash_after_extraction', default=True):
                send2trash(self.archive_path)
        except Exception as e:
            print(f"Failed to delete archive: {e}")
            
        self.start_auto_close()

    def on_extraction_error(self, error_msg):
        if "Wrong password" in error_msg:
            # If we were trying candidates, try next
            if not self.trying_user_password:
                self.try_next_password()
                return
            else:
                # User password failed, ask again
                reply = QMessageBox.warning(self, "Wrong Password", "The password was incorrect. Try again?", QMessageBox.Yes | QMessageBox.No)
                if reply == QMessageBox.Yes:
                    self.ask_user_password()
                    return

        self.lbl_status.setText(f"Error: {error_msg}")
        self.btn_close.setEnabled(True)
        QMessageBox.critical(self, "Extraction Failed", error_msg)

    def start_auto_close(self):
        try:
            val = self.config.get('delaytime', '0')
            delay = int(val) if val else 0
        except:
            delay = 0

        if delay <= 0:
            # Open the output folder and close immediately
            QTimer.singleShot(0, self.do_close)
            return

        self.lbl_status.setText(f"Closing in {delay} seconds...")
        self.pb_extract.hide()
        self.pb_close.show()
        self.btn_close.setEnabled(True)
        
        self.total_ms = delay * 1000
        self.remaining_ms = self.total_ms
        self.pb_close.setMaximum(10000)
        self.pb_close.setValue(0)
        
        self.auto_close_timer.start(50) # Update every 50ms

    def update_auto_close(self):
        if self.total_ms <= 0:
            self.auto_close_timer.stop()
            self.do_close()
            return

        self.remaining_ms -= 50
        
        progress_val = int(((self.total_ms - self.remaining_ms) / self.total_ms) * 10000)
        self.pb_close.setValue(progress_val)
        
        seconds_left = max(0, self.remaining_ms / 1000)
        self.lbl_status.setText(f"Closing in {seconds_left:.1f} seconds...")

        if self.remaining_ms <= 0:
            self.auto_close_timer.stop()
            self.do_close()

    def on_manual_close(self):
        self.auto_close_timer.stop()
        self.close()

    def do_close(self):
        if self.output_dir and os.path.exists(self.output_dir):
            try:
                os.startfile(self.output_dir)
            except:
                pass
        self.close()

def main():
    app = QApplication(sys.argv)
    app.setStyle(QStyleFactory.create("Fusion"))

    archive_path = None
    if len(sys.argv) > 1:
        # Filter out flags if any (though we only have one)
        args = [a for a in sys.argv[1:] if not a.startswith('--')]
        if args:
            archive_path = args[0]

    window = ExtractorWindow(archive_path)
    window.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
