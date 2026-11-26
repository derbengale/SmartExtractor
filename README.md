# Smart Archive Extractor

A smart, automated archive extractor for Windows built with Python and PySide6. It uses a bundled 7-Zip to extract archives, handles passwords intelligently, and cleans up after itself.

## Features

*   **Automated Extraction**: Automatically extracts archives to a folder with the same name.
*   **Smart Password Handling**:
    *   Checks a `passwords.txt` file for common passwords.
    *   Prompts the user if no saved password works.
    *   Optionally auto-saves successful user-entered passwords.
*   **Auto-Close**: Shows a progress bar and automatically closes/opens the folder after extraction (configurable delay).
*   **Cleanup**: 
    *   Can move the original archive to the Recycle Bin after successful extraction.
    *   Can permanently delete the archive (configurable).
*   **File Associations**: Can register itself as the default handler for common archive formats (`.zip`, `.7z`, `.rar`, etc.) without requiring Admin privileges.
*   **Installer Sets Defaults**: During installation, SmartExtractor can be set as the **actual default program** for all supported archive formats — per-user (no admin needed, via bundled SetUserFTA) or system-wide (asks for administrator rights via UAC).
*   **Modern UI**: Dark-themed GUI using PySide6.
*   **Extract → Open → Delete**: By default archives are extracted, the output folder is opened and the original archive is deleted immediately (all configurable).
*   **Portable/Bundled**: Comes with 7-Zip bundled, so no external installation is required.

## Requirements

*   Windows 10/11
*   Python 3.13+ (for building from source).

## Installation / Building

1.  **Install Dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **Build Installer**:
    ```bash
    python build_installer.py
    ```
    This will create `SmartExtractorInstaller.exe` which installs the application to `%LOCALAPPDATA%\SmartExtractor`.

## Usage

1.  **Run the Application**: Double-click `SmartExtractor.exe` or drag an archive onto it.
2.  **File Associations**: On first run, it will ask to register itself as the default handler for supported archive types.
3.  **Configuration**:
    *   `config.ini` is located in `%LOCALAPPDATA%\SmartExtractor\`.
    *   `delaytime`: Seconds to wait before auto-closing (default: 0 — extract, open the folder and delete the archive immediately).
    *   `autosave_passwords`: Set to `true` to save manually entered passwords to `passwords.txt`.
    *   `move_to_trash_after_extraction`: Set to `true` to move archive to Recycle Bin after success.
    *   `remove_permanently`: Set to `true` to permanently delete archive (overrides trash setting). Default: `true`.
4.  **Passwords**:
    *   Add common passwords to `passwords.txt` (one per line) in `%LOCALAPPDATA%\SmartExtractor\`.

## Configuration (`config.ini`)

```ini
[General]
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
```

## Structure

See [Structure.md](Structure.md) for a diagram of the program's architecture.

## License & Third-Party Notices

This project bundles third-party components. Their licenses are included in the distribution:

*   **7-Zip** (Igor Pavlov) — used for archive extraction. Distributed under the **GNU LGPL** (some code under BSD 2/3-clause). The full license text is included at [`7zip/License.txt`](7zip/License.txt) and is displayed during installation. 7-Zip is © 1999–2025 Igor Pavlov. Redistributions in binary form reproduce the related license information as required by the LGPL.
*   **SetUserFTA** (Kolbicz IT, Christoph Kolbicz) — used by the installer to set per-user default file associations. Freeware for personal, non-commercial use. License text included at `tools/SetUserFTA_EULA.txt` in the repository and `SetUserFTA_EULA.txt` in the installation folder.
*   **PySide6 / Qt** (The Qt Company) — GUI framework, distributed under the **LGPLv3**.
*   **send2trash** — permissive open source library (BSD-style).

See the [Credits & Attribution](#credits--attribution) section below.

## Credits & Attribution

*   **Icon**: <a href="https://www.flaticon.com/free-icons/document" title="document icons">Document icons created by Freepik - Flaticon</a>
*   **7-Zip**: This project uses [7-Zip](https://www.7-zip.org/) (Igor Pavlov) for archive extraction. 7-Zip is licensed under the GNU LGPL — full terms in `7zip/License.txt`.
*   **SetUserFTA**: Used to set default file associations during installation ([setuserfta.com](https://setuserfta.com), freeware for personal use).
*   **Development**: Created by **GitHub Copilot** (using Gemini 3 Pro).
