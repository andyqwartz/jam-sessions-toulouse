#!/bin/sh
# Génère les PNG de site/icons/ à partir des SVG (spec 8.5). Requiert rsvg-convert (librsvg).
set -e
cd "$(dirname "$0")/.."
for t in 32 192 512; do rsvg-convert -w $t -h $t site/icons/favicon.svg -o site/icons/icon-$t.png; done
# iOS arrondit lui-même les coins : l'icône 180 px est pleine, comme la maskable.
rsvg-convert -w 180 -h 180 outils/apple.svg -o site/icons/icon-180.png
rsvg-convert -w 512 -h 512 outils/maskable.svg -o site/icons/icon-512-maskable.png
ls -la site/icons
