@echo off
setlocal enabledelayedexpansion

echo ============================================================
echo   PDF Tools Pro - Build System v1.0.0
echo   Date: %date% %time%
echo ============================================================
echo.

set PROJECT_DIR=%~dp0..
set SPEC_DIR=%~dp0
set DIST_DIR=%PROJECT_DIR%\dist
set BUILD_DIR=%PROJECT_DIR%\build

:: Check Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] Python non trouve dans le PATH
    pause
    exit /b 1
)

:: Check PyInstaller
python -m PyInstaller --version >nul 2>&1
if errorlevel 1 (
    echo [ERREUR] PyInstaller non installe
    echo   Installation: pip install pyinstaller
    pause
    exit /b 1
)

:: Clean previous builds
echo [1/6] Nettoyage des builds precedents...
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
if exist "%DIST_DIR%\PDFToolsPro.exe" del /f "%DIST_DIR%\PDFToolsPro.exe"
if exist "%DIST_DIR%\PDFToolsPro_DEBUG.exe" del /f "%DIST_DIR%\PDFToolsPro_DEBUG.exe"
echo       OK
echo.

:: Build Production
echo [2/6] Build PRODUCTION (console=False, strip=True, upx=True)...
echo ============================================================
python -m PyInstaller "%SPEC_DIR%build_PDFToolsPro.spec" ^
    --distpath "%DIST_DIR%" ^
    --workpath "%BUILD_DIR%" ^
    --clean --noconfirm
echo ============================================================

if not exist "%DIST_DIR%\PDFToolsPro.exe" (
    echo [ERREUR] Build production ECHOUE
    echo   Lancez le build DEBUG pour diagnostiquer
    goto :build_debug
)

:: Get file size
for %%I in ("%DIST_DIR%\PDFToolsPro.exe") do set PROD_SIZE=%%~zI
set /a PROD_SIZE_MB=!PROD_SIZE! / 1048576
echo [OK] PDFToolsPro.exe - !PROD_SIZE_MB! Mo
echo.

:: Build Debug
:build_debug
echo [3/6] Build DEBUG (console=True, debug=True)...
echo ============================================================
python -m PyInstaller "%SPEC_DIR%build_PDFToolsPro_debug.spec" ^
    --distpath "%DIST_DIR%" ^
    --workpath "%BUILD_DIR%" ^
    --clean --noconfirm
echo ============================================================

if not exist "%DIST_DIR%\PDFToolsPro_DEBUG.exe" (
    echo [ERREUR] Build debug ECHOUE
    pause
    exit /b 1
)

for %%I in ("%DIST_DIR%\PDFToolsPro_DEBUG.exe") do set DBG_SIZE=%%~zI
set /a DBG_SIZE_MB=!DBG_SIZE! / 1048576
echo [OK] PDFToolsPro_DEBUG.exe - !DBG_SIZE_MB! Mo
echo.

:: Cleanup build artifacts
echo [4/6] Nettoyage des artefacts de build...
if exist "%BUILD_DIR%" rmdir /s /q "%BUILD_DIR%"
echo       OK
echo.

:: Verification
echo [5/6] Verification post-build...
echo ============================================================
echo.
echo   Executable production:
if exist "%DIST_DIR%\PDFToolsPro.exe" (
    echo     [OK] PDFToolsPro.exe existe - !PROD_SIZE_MB! Mo
    if !PROD_SIZE_MB! GTR 100 (
        echo     [ATTENTION] Taille > 100 Mo - verifier les exclusions
    ) else (
        echo     [OK] Taille acceptable
    )
) else (
    echo     [NOK] PDFToolsPro.exe MANQUANT
)
echo.
echo   Executable debug:
if exist "%DIST_DIR%\PDFToolsPro_DEBUG.exe" (
    echo     [OK] PDFToolsPro_DEBUG.exe existe - !DBG_SIZE_MB! Mo
) else (
    echo     [NOK] PDFToolsPro_DEBUG.exe MANQUANT
)
echo.
echo ============================================================

:: Summary
echo [6/6] Resume du build
echo ============================================================
echo.
echo   Production:  %DIST_DIR%\PDFToolsPro.exe
echo   Debug:       %DIST_DIR%\PDFToolsPro_DEBUG.exe
echo.
echo   Pour tester la version production:
echo     start "" "%DIST_DIR%\PDFToolsPro.exe"
echo.
echo   Pour diagnostiquer des problemes:
echo     "%DIST_DIR%\PDFToolsPro_DEBUG.exe"
echo.
echo ============================================================

pause
