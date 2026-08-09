@echo off
echo ============================================
echo   Totoloto Premium Pro v1.0.0
echo ============================================
echo.

cd /d "%~dp0"

if not exist ".venv" (
    echo A criar ambiente virtual...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    echo A instalar dependencias...
    pip install -r requirements.txt
) else (
    call .venv\Scripts\activate.bat
)

echo.
echo A iniciar Totoloto Premium Pro...
python app.py

pause
