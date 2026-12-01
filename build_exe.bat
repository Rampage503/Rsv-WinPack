@echo off
setlocal
cd /d "%~dp0"

echo ==========================================
echo   Rsv WinPack - compilando a .exe
echo ==========================================
echo.

echo [1/3] Instalando dependencias...
python -m pip install -r requirements-build.txt
if errorlevel 1 goto :error

set EXTRA=
if exist rsv.ico set EXTRA=--icon rsv.ico --add-data "rsv.ico;."
if exist rsv_logo.png set EXTRA=%EXTRA% --add-data "rsv_logo.png;."

echo.
echo [2/3] Compilando (puede tardar un par de minutos)...
python -m PyInstaller --noconfirm --clean --onefile --noconsole --uac-admin ^
  --name RsvWinPack %EXTRA% ^
  --collect-all customtkinter ^
  --add-data "catalogo.json;." ^
  rsv_winpack.py
if errorlevel 1 goto :error

echo.
echo [3/3] Copiando el catalogo junto al .exe...
copy /Y catalogo.json dist\catalogo.json >nul

echo.
echo ==========================================
echo   LISTO: dist\RsvWinPack.exe
echo   Deja catalogo.json en la misma carpeta
echo   para poder editarlo sin recompilar.
echo ==========================================
pause
exit /b 0

:error
echo.
echo *** Algo fallo. Revisa el mensaje de arriba. ***
pause
exit /b 1
