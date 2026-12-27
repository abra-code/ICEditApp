#!/bin/bash
# Checks ICEdit itself, installed by install-applet.sh: what the symbol picker and the export run, with
# ICEdit's own Python. A symbol is drawn from its font, a new icon gets it as a layer, and that icon is
# exported as one SVG.
#
# Usage: check-icedit.sh

app="$HOME/Applications/ICEdit.app"
python="$app/Contents/Library/Python/bin/python3"
helpers="$app/Contents/Helpers"
work="$(/usr/bin/mktemp -d)" || exit 1
export PYTHONDONTWRITEBYTECODE=1

PYTHONPATH="$app/Contents/Library/Packages" GLYPHSVG_MATERIAL_DIR="$helpers/glyphsvg/material" \
    "$python" "$helpers/glyphsvg/glyphsvg.py" --material=rounded home 256 "--output=$work/home.svg" || exit 1
"$python" "$helpers/icedit/icedit" create "$work/Check.icon" '#0088FF' || exit 1
"$python" "$helpers/icedit/icedit" add_svg --auto-scale "$work/Check.icon" "$work/home.svg" home || exit 1
"$python" "$helpers/icedit/icedit" compose_linux "$work/Check.icon" --output "$work/Check.svg" || exit 1

# The exported file has the layer, with the symbol's outline in it
drawn="$(/usr/bin/sed -n '/id="layer-1"/,$p' "$work/Check.svg" | /usr/bin/grep -c '<path ')"
if [ "$drawn" -eq 0 ]; then
    echo "::error::the exported SVG does not have the symbol:"
    /usr/bin/head -c 2000 "$work/Check.svg"
    exit 1
fi
echo "ICEdit checked"
