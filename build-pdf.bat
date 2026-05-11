@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

rem ============================================================
rem  build-pdf.bat -- Erzeugt PDF aus Zutrittskontrolle_vs_Sanierung.adoc
rem  Dateiname enthält die Versionsnummer aus :revnumber:
rem ============================================================

set "DOCKER_IMAGE=asciidoctor/docker-asciidoctor:latest"
set "WORKDIR=/documents"
if "%~1"=="" (
    set "SOURCE=Zutrittskontrolle_vs_Sanierung.adoc"
) else (
    set "SOURCE=%~1"
)

rem -- Versionsnummer aus .adoc lesen --
set "VERSION="
for /f "tokens=2 delims= " %%V in ('findstr /b ":revnumber:" %SOURCE%') do set "VERSION=%%V"
if "%VERSION%"=="" (
    echo [FEHLER] Keine :revnumber: in %SOURCE% gefunden.
    exit /b 1
)
for %%F in (%SOURCE%) do set "BASENAME=%%~nF"
set "OUTPUT=%BASENAME%_v%VERSION%.pdf"

rem -- Variablen aus kosten.yaml generieren --
echo [INFO] Generiere Variablen aus kosten.yaml...
python generate_variablen.py
if errorlevel 1 (
    echo [FEHLER] Variablen-Generierung fehlgeschlagen. Abbruch.
    exit /b 1
)
echo.

rem -- Pruefe ob Docker laeuft --
docker info >nul 2>&1
if errorlevel 1 (
    echo [FEHLER] Docker ist nicht gestartet oder nicht installiert.
    echo Bitte Docker Desktop starten und erneut versuchen.
    exit /b 1
)

rem -- Docker-Image ziehen falls nicht vorhanden --
docker image inspect %DOCKER_IMAGE% >nul 2>&1
if errorlevel 1 (
    echo [INFO] Docker-Image wird heruntergeladen: %DOCKER_IMAGE%
    docker pull %DOCKER_IMAGE%
)

rem -- PDF erzeugen --
echo [INFO] Erzeuge PDF: %OUTPUT%

docker run --rm ^
    -v "%cd%:%WORKDIR%" ^
    -w "%WORKDIR%" ^
    %DOCKER_IMAGE% ^
    asciidoctor-pdf ^
        -a pdf-theme=default-with-font-fallbacks ^
        -a pdf-fontsdir=/usr/share/fonts ^
        -a scripts=cjk ^
        -a allow-uri-read ^
        -a icons=font ^
        -a lang=de ^
        -a toc=left ^
        -a toclevels=3 ^
        -a sectnums ^
        -a source-highlighter=rouge ^
        -o "%OUTPUT%" ^
        "%SOURCE%"

if exist "%OUTPUT%" (
    echo [OK] Erfolgreich erstellt: %OUTPUT%
) else (
    echo [FEHLER] Fehler beim Erstellen von: %OUTPUT%
)
