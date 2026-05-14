@echo off
REM ==========================================================
REM  PDF Tools Pro -- script de build (production + debug)
REM ==========================================================
REM  Genere :
REM    build\dist\PDFToolsPro.exe        (windowed, production)
REM    build\dist\PDFToolsPro-debug.exe  (console, debug)
REM  Audit "Prompt Executable" -- 2026-05-14
REM ==========================================================

setlocal
cd /d "%~dp0\.."

REM Selection du Python 3.13 (requires-python ">=3.13" de pyproject.toml).
where py >nul 2>&1
if %errorlevel% equ 0 (
    set "PY=py -3.13"
) else (
    set "PY=python"
)

echo === Python utilise ===
%PY% --version

echo.
echo === Kill anciens processus eventuels ===
taskkill /F /IM PDFToolsPro.exe        >nul 2>&1
taskkill /F /IM PDFToolsPro-debug.exe  >nul 2>&1

echo.
echo === BUILD PRODUCTION (windowed) ===
%PY% -m PyInstaller build\build_PDFToolsPro.spec ^
     --workpath build\_work ^
     --distpath build\dist ^
     --clean --noconfirm
if %errorlevel% neq 0 (
    echo *** ECHEC build production ***
    exit /b %errorlevel%
)

echo.
echo === BUILD DEBUG (console) ===
%PY% -m PyInstaller build\build_PDFToolsPro_debug.spec ^
     --workpath build\_work ^
     --distpath build\dist ^
     --clean --noconfirm
if %errorlevel% neq 0 (
    echo *** ECHEC build debug ***
    exit /b %errorlevel%
)

echo.
echo === VERIFICATIONS ===
if exist "build\dist\PDFToolsPro.exe"        echo  [OK] build\dist\PDFToolsPro.exe
if exist "build\dist\PDFToolsPro-debug.exe"  echo  [OK] build\dist\PDFToolsPro-debug.exe

echo.
echo === Lancement test production (8s puis fermeture) ===
start /B "" "build\dist\PDFToolsPro.exe"
timeout /t 8 /nobreak >nul
taskkill /F /IM PDFToolsPro.exe >nul 2>&1

echo.
echo === Lancement test debug (console visible, 8s) ===
start /B "" "build\dist\PDFToolsPro-debug.exe"
timeout /t 8 /nobreak >nul
taskkill /F /IM PDFToolsPro-debug.exe >nul 2>&1

echo.
echo === FIN ===
echo Les binaires sont dans build\dist\
endlocal
pause
