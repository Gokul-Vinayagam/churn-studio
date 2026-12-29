# Windows desktop edition

A single `ChurnStudio.exe` for Windows 10/11 x64. Python, model inference,
preprocessing, reference data, SHAP and the dashboard are bundled. No Python
installation or paid account is needed. A browser is needed to display the UI.

Double-click the EXE and wait for extraction/startup. The launcher opens a private
127.0.0.1 address. Keep the small launcher window open while using the dashboard;
close it to stop the server. Closing only the browser tab leaves the server running.
Saved records and diagnostic logs live in `%LOCALAPPDATA%\ChurnStudio`, outside the
temporary extraction folder, so they survive restarts. Treat that folder as private.
The bottom attribution is normal page content and does not overlay controls.

This is an unsigned executable. Windows may show an unknown-publisher warning;
no certificate or signing service has been purchased. It does not require admin
rights. First startup takes longer because the one-file bundle extracts its runtime.
The packaged app remains a local dashboard, not a chatbot or hosted service.

Build on Windows with Python 3.12 using `.github/workflows/windows-exe.yml`.
The workflow runs the Python suite, builds with PyInstaller, then tests the actual
EXE with networking disabled for predictions/SHAP and with Chromium on localhost.
Build dependencies require internet; the resulting app does not need internet.
No models are retrained. The previous source ZIP and audited archive are preserved.

## Verified executable and download

The [Windows workflow](https://github.com/Gokul-Vinayagam/churn-studio/actions/runs/52359558671)
passed on source `840468f0d291c23b85646d3cd0ee91e2d488a42a`.
It ran 56 Python tests, then built and tested the actual packaged executable:
offline predictions/SHAP/SQLite, agreement with source predictions, seven pages,
individual prediction/save, bundled CSV upload/export, footer rendering, and native
launcher shutdown/restart persistence. This is Windows runner evidence, not an
exhaustive test of every Windows installation or antivirus product.

| File | Purpose | Size |
|---|---|---:|
| `ChurnStudio.exe` | Double-click to run the application | 209,014,742 bytes |
| `ChurnStudio.exe.sha256` | Optional text checksum; not an application | 83 bytes |

SHA-256 of the delivered EXE:

```text
156540b1b237227703e2a795e4e44c00bc327ff24d9de3b49d0cbd20cf2527ce
```

To download through GitHub, sign in with repository access, open the successful
workflow above, download `ChurnStudio-Windows` from **Artifacts**, and extract it.
Artifacts have 14-day retention and are not a permanent distribution service.
If expired, use the owner's preserved verified EXE, or manually run the Windows
workflow and review its new acceptance results. A rebuild may produce a different
checksum; do not reuse the recorded checksum for different bytes.

No public release asset has been published. Executables are deliberately excluded
from Git source history. A failed download must be retried from the actual EXE
source; renaming `.sha256` to `.exe` does not recover or create the application.
The standalone website needs the actual EXE next to `index.html`; its checksum
alone is insufficient. See [the current release guide](CURRENT_RELEASE.md).
