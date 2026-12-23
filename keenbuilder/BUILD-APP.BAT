@echo off
rem Make KeenBuilder.exe yourself (needs Python 3 for Windows): dist\KeenBuilder.exe
cd /d "%~dp0.."
python -m pip install pyinstaller
python -m PyInstaller --noconfirm keenbuilder\keenbuilder.spec
echo.
echo KeenBuilder.exe is in the dist folder.
pause
