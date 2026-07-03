@echo off
setlocal
cd /d "%~dp0"

REM Проверяем, установлен ли eel; если нет — ставим из requirements.txt
python -c "import eel" 2>nul
if errorlevel 1 (
    echo Устанавливаю зависимости...
    python -m pip install -r requirements.txt
)

where pythonw >nul 2>nul
if %ERRORLEVEL%==0 (
    start "" pythonw "%~dp0app.py"
) else (
    start "" python "%~dp0app.py"
)
