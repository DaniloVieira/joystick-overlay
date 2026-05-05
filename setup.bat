@echo off
echo ============================================
echo  Joystick Overlay — Setup
echo ============================================
echo.

where python >nul 2>&1
if %errorlevel% neq 0 (
    echo ERRO: Python nao encontrado.
    echo Instale em https://www.python.org/downloads/
    echo Marque "Add Python to PATH" durante a instalacao.
    pause
    exit /b 1
)

echo Instalando dependencias...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

echo.
echo Gerando icone...
python create_icon.py

echo.
echo ============================================
echo  Setup concluido! Para executar:
echo    python main.py
echo.
echo  Para gerar o .exe:
echo    pyinstaller joystick_overlay.spec
echo ============================================
pause
