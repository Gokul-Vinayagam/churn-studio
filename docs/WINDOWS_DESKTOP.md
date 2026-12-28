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

Verification status: see the Windows workflow result; do not treat a completed
build alone as proof that the executable acceptance tests passed.
