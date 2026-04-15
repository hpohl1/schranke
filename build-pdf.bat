@echo off
chcp 65001 >nul 2>&1
setlocal enabledelayedexpansion

rem ============================================================
rem  build-pdf.bat -- Erzeugt PDF aus AsciiDoc via Docker
rem
rem  Verwendung:
rem    build-pdf.bat                                       alle .adoc im Verzeichnis
rem    build-pdf.bat Zutrittskontrolle_vs_Sanierung.adoc   bestimmte Datei
rem ============================================================

set "DOCKER_IMAGE=asciidoctor/docker-asciidoctor:latest"
set "WORKDIR=/documents"

rem -- Pruefe ob Docker laeuft --
docker info >nul 2>&1
if errorlevel 1 (
    echo [FEHLER] Docker ist nicht gestartet oder nicht installiert.
    echo Bitte Docker Desktop starten und erneut versuchen.
    exit /b 1
)

rem -- Bestimme Quelldateien --
set "FILE_COUNT=0"
if "%~1"=="" (
    for %%F in (*.adoc) do set /a FILE_COUNT+=1
    if !FILE_COUNT! equ 0 (
        echo [FEHLER] Keine .adoc Dateien gefunden.
        exit /b 1
    )
) else (
    set "FILE_COUNT=1"
)

rem -- Docker-Image ziehen falls nicht vorhanden --
docker image inspect %DOCKER_IMAGE% >nul 2>&1
if errorlevel 1 (
    echo [INFO] Docker-Image wird heruntergeladen: %DOCKER_IMAGE%
    docker pull %DOCKER_IMAGE%
)

rem -- PDF erzeugen --
if "%~1"=="" (
    for %%F in (*.adoc) do call :build_pdf "%%F"
) else (
    :argloop
    if "%~1"=="" goto :done
    call :build_pdf "%~1"
    shift
    goto :argloop
)

:done
echo.
echo [OK] Fertig.
exit /b 0

rem ============================================================
:build_pdf
rem ============================================================
set "FILEPATH=%~1"
set "BASENAME=%~n1"

if not exist "%FILEPATH%" (
    echo [FEHLER] Datei nicht gefunden: %FILEPATH%
    exit /b 1
)

echo [INFO] Erzeuge PDF: %BASENAME%.pdf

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
        -o "%BASENAME%.pdf" ^
        "%FILEPATH%"

if exist "%BASENAME%.pdf" (
    echo [OK] Erfolgreich erstellt: %BASENAME%.pdf
) else (
    echo [FEHLER] Fehler beim Erstellen von: %BASENAME%.pdf
)
exit /b 0
