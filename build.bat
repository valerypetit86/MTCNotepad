@echo off
setlocal EnableDelayedExpansion
cd /d "%~dp0"

rem ======================================================================
rem  MTC Notepad - compilation
rem
rem  Usage : build.bat [onedir^|onefile] [zip^|nozip] [src^|nosrc]
rem  Sans argument, les choix sont demandes a l'ecran.
rem
rem  Un auto-test (selftest.py) est lance avant la compilation ; la
rem  variable SKIP_SELFTEST=1 permet de l'ignorer.
rem
rem  Resultat dans release\ :
rem     - MTCNotepad\ (onedir) ou MTCNotepad.exe (onefile) : derniere
rem       compilation, ECRASEE a chaque execution
rem     - v<version>\MTCNotepad_v<version>.zip          (archive du programme)
rem     - v<version>\MTCNotepad_v<version>_sources.zip  (archive des sources)
rem  Les archives des versions precedentes (dossiers release\v<autre>\ et
rem  .zip poses directement dans release\) sont supprimees : il ne reste que
rem  la version en cours (programme, programme zippe, sources zippees).
rem ======================================================================

rem --- Verifications -----------------------------------------------------
where python >nul 2>&1 || (echo *** Python introuvable dans le PATH & exit /b 1)
python -c "import PyInstaller" >nul 2>&1 || (echo *** PyInstaller absent : pip install -r requirements-build.txt & exit /b 1)
if not exist "main.spec" (echo *** main.spec introuvable & exit /b 1)

for /f %%v in ('python -c "import version; print(version.__version__)"') do set VERSION=%%v
if not defined VERSION (echo *** Version illisible dans version.py & exit /b 1)

rem --- Choix -------------------------------------------------------------
set "MODE=%~1"
set "ZIP=%~2"
set "SRC=%~3"

if "%MODE%"=="" (
    choice /c DF /n /m "Mode : [D] onedir (dossier, demarrage rapide)  [F] onefile (un seul .exe) ? "
    if errorlevel 2 (set "MODE=onefile") else (set "MODE=onedir")
)
if /i not "%MODE%"=="onedir" if /i not "%MODE%"=="onefile" (echo *** Mode invalide : %MODE% & exit /b 1)

if "%ZIP%"=="" (
    choice /c ON /n /m "Creer une archive .zip (O/N) ? "
    if errorlevel 2 (set "ZIP=nozip") else (set "ZIP=zip")
)
if "%SRC%"=="" (
    choice /c ON /n /m "Creer aussi une archive .zip des sources (O/N) ? "
    if errorlevel 2 (set "SRC=nosrc") else (set "SRC=src")
)

set "OUT=release\v%VERSION%"
set "APPNAME=MTCNotepad_v%VERSION%"
set "LIVE=release\MTCNotepad"
set SKIP_SELFTEST=1

rem --- Auto-test (SKIP_SELFTEST=1 pour l'ignorer) ------------------------
rem  code 0 = OK ; 1 = echec logique (build arrete) ; 2 = echec du seul test d'interface (avertissement)
if "%SKIP_SELFTEST%"=="1" (
    echo === Auto-test ignore ^(SKIP_SELFTEST=1^) ===
    goto :after_selftest
)
echo.
echo === Auto-test ===
python selftest.py
set "ST=!errorlevel!"
if "!ST!"=="1" goto :error_selftest
if "!ST!"=="2" (
    echo *** Avertissement : le test d'interface a echoue ^(details ci-dessus^).
    if "%~1"=="" (
        choice /c ON /n /m "Continuer quand meme la compilation (O/N) ? "
        if errorlevel 2 goto :error_selftest
    )
)
:after_selftest

echo.
echo === Compilation de MTC Notepad v%VERSION% - %MODE% ===

rem --- Compilation -------------------------------------------------------
python make_assets.py || goto :error

if exist build rmdir /s /q build
if exist dist rmdir /s /q dist

if /i "%MODE%"=="onefile" (set "MTC_ONEFILE=1") else (set "MTC_ONEFILE=0")
python -m PyInstaller --noconfirm --clean main.spec || goto :error

rem Control Flow Guard retire de l'exe : sinon Windows arrete l'emulateur Unicorn (code JIT)
rem pendant la compilation (0xC0000409). Voir pe_no_cfg.py.
if /i "%MODE%"=="onefile" (python pe_no_cfg.py "dist\MTCNotepad.exe" || goto :error) else (python pe_no_cfg.py "dist\MTCNotepad\MTCNotepad.exe" || goto :error)

rem --- Programme compile a la racine de release\ (ecrase a chaque fois) -----
if not exist "release" mkdir "release"

rem Laisse l'antivirus / la synchronisation finir de scanner les nouveaux fichiers
timeout /t 3 /nobreak >nul

if exist "%LIVE%" (
    call :retry rmdir /s /q "%LIVE%"
    if errorlevel 1 goto :error
)
if exist "%LIVE%.exe" (
    call :retry del /f /q "%LIVE%.exe"
    if errorlevel 1 goto :error
)

if /i "%MODE%"=="onefile" goto :move_onefile

call :retry move "dist\MTCNotepad" "%LIVE%"
if errorlevel 1 goto :error
set "LIVEPATH=%LIVE%"
goto :after_move

:move_onefile
call :retry move "dist\MTCNotepad.exe" "%LIVE%.exe"
if errorlevel 1 goto :error
set "LIVEPATH=%LIVE%.exe"

:after_move

rem --- Archives versionnees (dossier cree seulement si necessaire) -----------
if /i not "%ZIP%"=="zip" if /i not "%SRC%"=="src" goto :cleanup
if not exist "%OUT%" mkdir "%OUT%"
if errorlevel 1 goto :error

if /i not "%ZIP%"=="zip" goto :skip_zip
set "PSCMD=try { Compress-Archive -Path '%LIVEPATH%' -DestinationPath '%OUT%\%APPNAME%.zip' -Force -ErrorAction Stop } catch { Write-Host $_; exit 1 }"
call :retry powershell -NoProfile -Command "!PSCMD!"
if errorlevel 1 goto :error

:skip_zip
if /i not "%SRC%"=="src" goto :cleanup
set "SRCDIR=build\%APPNAME%_sources"
if not exist "build" mkdir "build"
if exist "%SRCDIR%" rmdir /s /q "%SRCDIR%"
mkdir "%SRCDIR%"
if errorlevel 1 goto :error
for %%f in (*.py main.spec build.bat translations.csv CHANGELOG.md requirements.txt requirements-build.txt .gitignore) do (
    if exist "%%f" copy /y "%%f" "%SRCDIR%\" >nul
)
set "PSCMD=try { Compress-Archive -Path '%SRCDIR%' -DestinationPath '%OUT%\%APPNAME%_sources.zip' -Force -ErrorAction Stop } catch { Write-Host $_; exit 1 }"
call :retry powershell -NoProfile -Command "!PSCMD!"
if errorlevel 1 goto :error

rem --- Nettoyage (non bloquant) -------------------------------------------
:cleanup
rem Anciennes versions : seule la version en cours est gardee dans release\
for /d %%d in ("release\v*") do (
    if /i not "%%~nxd"=="v%VERSION%" (
        echo Suppression de l'ancienne version : %%~nxd
        call :retry rmdir /s /q "%%d"
        if errorlevel 1 echo   ^(%%~nxd non supprime : fichiers verrouilles^)
    )
)
for %%z in ("release\*.zip") do (
    echo Suppression de l'ancienne archive : %%~nxz
    del /f /q "%%z" 2>nul
)
if exist build rmdir /s /q build 2>nul
if exist dist rmdir /s /q dist 2>nul
if exist build echo (Dossier build\ non supprime : fichiers verrouilles, il sera nettoye a la prochaine compilation)

echo.
echo === Termine ===
echo Programme : %LIVEPATH%
if exist "%OUT%" (
    echo Archives  : %OUT%
    dir /b "%OUT%"
)
if "%~1"=="" pause
exit /b 0

rem --- Execute une commande avec 5 essais (fichiers verrouilles par l'antivirus) ---
:retry
set "N=0"
:retry_loop
set /a N+=1
%*
if not errorlevel 1 exit /b 0
if %N% geq 5 exit /b 1
echo   fichier verrouille, nouvel essai %N%/5 ...
timeout /t 3 /nobreak >nul
goto :retry_loop

:error_selftest
echo.
echo *** ECHEC de l'auto-test : compilation annulee.
echo     Corrigez l'erreur affichee ci-dessus, ou lancez avec SKIP_SELFTEST=1 pour passer outre.
if "%~1"=="" pause
exit /b 1

:error
echo.
echo *** ECHEC de la compilation ***
if "%~1"=="" pause
exit /b 1
