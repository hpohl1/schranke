#Requires -Version 5.1
<#
.SYNOPSIS
    Erzeugt PDF aus AsciiDoc-Dateien via Docker (asciidoctor-pdf).

.DESCRIPTION
    Startet den offiziellen asciidoctor/docker-asciidoctor Container
    und erzeugt aus .adoc Dateien druckfertige PDFs.

.EXAMPLE
    .\build-pdf.ps1
    Erzeugt PDFs fuer alle .adoc Dateien im aktuellen Verzeichnis.

.EXAMPLE
    .\build-pdf.ps1 Zutrittskontrolle_vs_Sanierung.adoc
    Erzeugt PDF fuer eine bestimmte Datei.
#>
param(
    [Parameter(Position = 0, ValueFromRemainingArguments)]
    [string[]]$Files
)

$ErrorActionPreference = "Stop"
$DockerImage = "asciidoctor/docker-asciidoctor:latest"
$WorkDir = "/documents"

# -- Pruefe ob Docker laeuft --
try {
    docker info 2>&1 | Out-Null
    if ($LASTEXITCODE -ne 0) { throw }
}
catch {
    Write-Host "[FEHLER] Docker ist nicht gestartet oder nicht installiert." -ForegroundColor Red
    Write-Host "Bitte Docker Desktop starten und erneut versuchen."
    exit 1
}

# -- Bestimme Quelldateien --
if (-not $Files -or $Files.Count -eq 0) {
    $Files = Get-ChildItem -Filter "*.adoc" -Name
    if ($Files.Count -eq 0) {
        Write-Host "[FEHLER] Keine .adoc Dateien gefunden." -ForegroundColor Red
        exit 1
    }
}

# -- Docker-Image ziehen falls nicht vorhanden --
docker image inspect $DockerImage 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[INFO] Docker-Image wird heruntergeladen: $DockerImage" -ForegroundColor Yellow
    docker pull $DockerImage
}

# -- PDF fuer jede Datei erzeugen --
foreach ($File in $Files) {
    if (-not (Test-Path $File)) {
        Write-Host "[FEHLER] Datei nicht gefunden: $File" -ForegroundColor Red
        continue
    }

    $BaseName = [System.IO.Path]::GetFileNameWithoutExtension($File)
    Write-Host "[INFO] Erzeuge PDF: $BaseName.pdf" -ForegroundColor Yellow

    docker run --rm `
        -v "${PWD}:${WorkDir}" `
        -w $WorkDir `
        $DockerImage `
        asciidoctor-pdf `
            -a pdf-theme=default-with-font-fallbacks `
            -a pdf-fontsdir=/usr/share/fonts `
            -a scripts=cjk `
            -a allow-uri-read `
            -a icons=font `
            -a lang=de `
            -a toc=left `
            -a toclevels=3 `
            -a sectnums `
            -a source-highlighter=rouge `
            -o "$BaseName.pdf" `
            $File

    if (Test-Path "$BaseName.pdf") {
        Write-Host "[OK] Erfolgreich erstellt: $BaseName.pdf" -ForegroundColor Green
    }
    else {
        Write-Host "[FEHLER] Fehler beim Erstellen von: $BaseName.pdf" -ForegroundColor Red
    }
}

Write-Host ""
Write-Host "[OK] Fertig." -ForegroundColor Green
