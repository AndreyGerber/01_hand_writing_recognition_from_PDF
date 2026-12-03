@echo off
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Bitte zuerst installieren.bat ausfuehren.
    pause
    exit /b
)
echo Starte Handschrift-App ... das Browserfenster oeffnet sich gleich.
echo Zum Beenden dieses Fenster schliessen.
.venv\Scripts\python -m streamlit run app.py
pause