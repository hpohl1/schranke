#!/usr/bin/env bash
#
# build-pdf.sh -- Erzeugt PDF aus AsciiDoc-Dateien via Docker (asciidoctor-pdf)
#
# Verwendung:
#   ./build-pdf.sh                                         # alle .adoc im aktuellen Verzeichnis
#   ./build-pdf.sh Zutrittskontrolle_vs_Sanierung.adoc     # bestimmte Datei
#
set -euo pipefail

DOCKER_IMAGE="asciidoctor/docker-asciidoctor:latest"
WORKDIR="/documents"

# Farben fuer Ausgabe
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Pruefe ob Docker laeuft
if ! docker info > /dev/null 2>&1; then
    echo -e "${RED}Fehler: Docker ist nicht gestartet oder nicht installiert.${NC}"
    echo "Bitte Docker Desktop starten und erneut versuchen."
    exit 1
fi

# Bestimme Quelldateien
if [ $# -gt 0 ]; then
    FILES=("$@")
else
    FILES=(*.adoc)
fi

if [ ${#FILES[@]} -eq 0 ]; then
    echo -e "${RED}Fehler: Keine .adoc Dateien gefunden.${NC}"
    exit 1
fi

# Docker-Image ziehen falls nicht vorhanden
if ! docker image inspect "$DOCKER_IMAGE" > /dev/null 2>&1; then
    echo -e "${YELLOW}Docker-Image wird heruntergeladen: ${DOCKER_IMAGE}${NC}"
    docker pull "$DOCKER_IMAGE"
fi

# PDF fuer jede Datei erzeugen
for FILE in "${FILES[@]}"; do
    if [ ! -f "$FILE" ]; then
        echo -e "${RED}Datei nicht gefunden: ${FILE}${NC}"
        continue
    fi

    BASENAME=$(basename "$FILE" .adoc)
    echo -e "${YELLOW}Erzeuge PDF: ${BASENAME}.pdf${NC}"

    docker run --rm \
        -v "$(pwd):${WORKDIR}" \
        -w "${WORKDIR}" \
        "$DOCKER_IMAGE" \
        asciidoctor-pdf \
            -a pdf-theme=default-with-font-fallbacks \
            -a pdf-fontsdir=/usr/share/fonts \
            -a scripts=cjk \
            -a allow-uri-read \
            -a icons=font \
            -a lang=de \
            -a toc=left \
            -a toclevels=3 \
            -a sectnums \
            -a source-highlighter=rouge \
            -o "${BASENAME}.pdf" \
            "$FILE"

    if [ -f "${BASENAME}.pdf" ]; then
        echo -e "${GREEN}Erfolgreich erstellt: ${BASENAME}.pdf${NC}"
    else
        echo -e "${RED}Fehler beim Erstellen von: ${BASENAME}.pdf${NC}"
    fi
done

echo ""
echo -e "${GREEN}Fertig.${NC}"
