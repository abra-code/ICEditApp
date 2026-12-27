#!/bin/bash
# Puts the helpers this repository does not hold into ICEdit.app, with
# Distribution/update_linux_helpers.py, and packs the app and its tests into
# $RUNNER_TEMP/icedit-source.tar.gz for the build jobs: an artifact keeps no file permissions, a tar
# file does. The fonts are the publishers' current ones, as in the macOS build; the Python script draws
# a symbol of each before it changes the app.
#
# Usage: add-helpers.sh <ICEdit checkout> <glyphsvg checkout>
# Environment: RUNNER_TEMP.

checkout="$1"

/usr/bin/python3 "$checkout/Distribution/update_linux_helpers.py" "$checkout/ICEdit.app" --glyphsvg-repo "$2" || exit 1
/usr/bin/find "$checkout/ICEdit.app/Contents/Helpers/glyphsvg" -type f -exec /usr/bin/sha256sum {} + || exit 1
/usr/bin/tar -czf "$RUNNER_TEMP/icedit-source.tar.gz" -C "$checkout" ICEdit.app Tests || exit 1
