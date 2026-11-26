# Copilot Instructions — Smart Archive Extractor

Guidelines for GitHub Copilot (VS Code) when working in this repository. Follow these rules when building, modifying, or packaging the application.

## Project overview

Smart Archive Extractor is a per-user Windows archive extractor (Python + PySide6, bundled 7-Zip, no external dependencies). It is distributed as an Inno Setup installer that wraps a PyInstaller single-file executable.

## Non-negotiable rules

1. **Install to `%LOCALAPPDATA%` only.** The installer must always install the application to `%LOCALAPPDATA%\SmartExtractor` (`{localappdata}\SmartExtractor`). Never install to Program Files and never require administrator rights for the standard install (`PrivilegesRequired=lowest`).

2. **Manage all configuration in `%LOCALAPPDATA%`.** `config.ini` and `passwords.txt` are user data and must live in `%LOCALAPPDATA%\SmartExtractor` — never next to the executable.
   - The installer seeds `config.ini` only if it does not already exist (`Flags: onlyifdoesntexist uninsneveruninstall`) so user settings survive upgrades and are preserved on uninstall.

3. **Register file associations only on request.** The installer must offer association registration as an explicit, optional step (a task checkbox), never silently:
   - Per-user registration via `HKCU\Software\Classes` (no admin) — the default/recommended option.
   - Optionally a system-wide registration via `HKLM\Software\Classes` behind a UAC prompt (opt-in checkbox, `PrivilegesRequiredOverridesAllowed=dialog`).
   - Supported extensions: `.zip`, `.7z`, `.rar`, `.tar`, `.gz`, `.bz2`, `.xz`.
   - Use the single ProgID `SmartExtractor.Archive` with `DefaultIcon` and `shell\open\command` = `"{app}\SmartExtractor.exe" "%1"`.
   - Registry entries must be removed on uninstall (`uninsdeletekey` / `uninsdeletevalue`) and Explorer refreshed via `SHChangeNotify` after install and uninstall.
   - If the user does not choose registration, no file association may be touched.

4. **Keep the runtime fallback.** The app must retain its first-run association check (`check_associations` -> `register_associations`, HKCU only, no admin) and persist the answer in `config.ini` under `defaults_checked`. The installer registration and the runtime fallback must stay consistent (same ProgID, same extension list).

## Build pipeline

- `build.py` -> PyInstaller single-file `--windowed` exe into `dist\`.
- `setup.iss` -> Inno Setup 6 script; the single source of truth for install/registry behavior.
- `build_installer.py` -> runs `build.py`, locates `ISCC.exe`, compiles `setup.iss` into `SmartExtractorInstaller.exe`.
- Keep `SUPPORTED_EXTENSIONS` in `smart_extractor.py`, the `[Registry]` section in `setup.iss`, and the README/Structure docs in sync when supported formats change.

## Definition of done

- `python build_installer.py` produces `SmartExtractorInstaller.exe`; the standard install path needs no admin rights.
- A clean install puts the exe and config into `%LOCALAPPDATA%\SmartExtractor`.
- Selecting "Register file associations" in the installer sets the ProgID and extensions (HKCU; HKLM only when the system-wide task is selected) and uninstalling removes them.
- Not selecting registration leaves all file associations untouched.
