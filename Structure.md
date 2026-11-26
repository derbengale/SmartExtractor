# Program Structure

```mermaid
classDiagram
    class SmartExtractor {
        +main()
    }

    class Config {
        -config: ConfigParser
        +__init__()
        +get(key, default)
        +set(key, value)
        +save()
        +create_default()
    }

    class ExtractionWorker {
        +progress: Signal
        +status: Signal
        +finished_extraction: Signal
        +error: Signal
        +password_required: Signal
        -seven_zip_path: str
        -archive_path: str
        -password: str
        -is_cancelled: bool
        +__init__(seven_zip_path, archive_path, password)
        +run()
    }

    class ExtractorWindow {
        -archive_path: str
        -config: Config
        -seven_zip_path: str
        -output_dir: str
        -auto_close_timer: QTimer
        -candidate_passwords: list
        -current_password_attempt: str
        -trying_user_password: bool
        +__init__(archive_path)
        +find_7zip()
        +setup_ui()
        +show_about()
        +check_associations()
        +is_associated(ext)
        +trigger_registration()
        +register_associations()
        +start_extraction()
        +is_encrypted(filepath)
        +run_extraction(password)
        +on_extraction_complete(output_dir)
        +on_extraction_error(error_msg)
        +start_auto_close()
        +update_auto_close()
        +on_manual_close()
        +do_close()
        +load_passwords()
        +save_password(password)
        +try_next_password()
        +ask_user_password()
    }

    class BuildScript {
        +create_ico()
        +build()
    }
    
    class InstallerScript {
        +find_iscc()
        +build_installer()
    }

    SmartExtractor --> ExtractorWindow : creates
    ExtractorWindow --> Config : uses
    ExtractorWindow --> ExtractionWorker : creates & runs
    ExtractorWindow ..> "passwords.txt" : reads/writes
    ExtractorWindow ..> "config.ini" : reads/writes
    ExtractionWorker ..> "7z.exe" : executes subprocess
    BuildScript ..> "PyInstaller" : executes
    InstallerScript --> BuildScript : calls
    InstallerScript ..> "Inno Setup" : executes
```

## File Overview

| File | Description |
| --- | --- |
| `smart_extractor.py` | Main application logic, GUI (PySide6), and extraction handling. |
| `build.py` | Script to build the standalone executable using PyInstaller. |
| `build_installer.py` | Script to build the executable and then compile the Inno Setup installer. |
| `setup.iss` | Inno Setup configuration file for creating the installer. |
| `config.ini` | Configuration file for application settings (delay, defaults, autosave, cleanup). |
| `passwords.txt` | Text file containing a list of passwords to try for encrypted archives. |
| `requirements.txt` | Python dependencies required for the project. |
| `archive.png` | Icon used for the application. |
| `7zip/` | Directory containing bundled 7-Zip binaries. |
