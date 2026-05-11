#Requires -Version 5.1
<#
.SYNOPSIS
    Erzeugt PDF aus einer .adoc-Quelldatei via Docker.
    Dateiname enthält die Versionsnummer aus :revnumber:

.PARAMETER Source
    Pfad zur .adoc-Datei. Default: Zutrittskontrolle_vs_Sanierung.adoc

.EXAMPLE
    .\build-pdf.ps1
    .\build-pdf.ps1 -Source Kettenabsperrung_Umsetzung.adoc
#>

param(
    [string]$Source = "Zutrittskontrolle_vs_Sanierung.adoc"
)

$ErrorActionPreference = "Stop"
$DockerImage = "asciidoctor/docker-asciidoctor:latest"
$WorkDir = "/documents"

# -- Versionsnummer aus .adoc lesen --
$Version = (Select-String -Path $Source -Pattern "^:revnumber:\s+(.+)$").Matches.Groups[1].Value
if (-not $Version) {
    Write-Host "[FEHLER] Keine :revnumber: in $Source gefunden." -ForegroundColor Red
    exit 1
}
$BaseName = [System.IO.Path]::GetFileNameWithoutExtension($Source)
$Output = "${BaseName}_v${Version}.pdf"

# -- Variablen aus kosten.yaml generieren --
Write-Host "[INFO] Generiere Variablen aus kosten.yaml..." -ForegroundColor Yellow
python generate_variablen.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "[FEHLER] Variablen-Generierung fehlgeschlagen. Abbruch." -ForegroundColor Red
    exit 1
}
Write-Host ""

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

# -- Docker-Image ziehen falls nicht vorhanden --
docker image inspect $DockerImage 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "[INFO] Docker-Image wird heruntergeladen: $DockerImage" -ForegroundColor Yellow
    docker pull $DockerImage
}

# -- PDF erzeugen --
Write-Host "[INFO] Erzeuge PDF: $Output" -ForegroundColor Yellow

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
        -o $Output `
        $Source

if (Test-Path $Output) {
    Write-Host "[OK] Erfolgreich erstellt: $Output" -ForegroundColor Green
}
else {
    Write-Host "[FEHLER] Fehler beim Erstellen von: $Output" -ForegroundColor Red
}
