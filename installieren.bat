@echo off
cd /d "%~dp0"
echo Lege virtuelle Umgebung an (einmalig) ...
if not exist ".venv" python -m venv .venv
echo Installiere benoetigte Pakete (braucht Internet) ...
.venv\Scripts\python -m pip install --upgrade pip
.venv\Scripts\python -m pip install -r requirements.txt
echo.
echo Fertig. Jetzt start.bat doppelklicken.
pause