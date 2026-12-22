#!/bin/bash
# Stands in for ictool while the user picks another look: before it finishes, the
# window's look becomes $ICEDIT_TEST_NEXT_LOOK, as a second ICEdit.look.changed
# running beside this one would make it. Then it writes a file where it was told to.
# Named through $ICEDIT_ICTOOL.
output=""
previous=""
for argument in "$@"; do
    if [ "$previous" = "--output-file" ]; then
        output="$argument"
    fi
    previous="$argument"
done
if [ -z "$output" ]; then
    echo "look-switching-ictool: no --output-file" >&2
    exit 1
fi
document="${OMC_PARENT_DIALOG_GUID:-$OMC_ACTIONUI_WINDOW_UUID}"
"$OMC_OMC_SUPPORT_PATH/pasteboard" "icedit_look_$document" set "${ICEDIT_TEST_NEXT_LOOK:?}"
printf 'drawn in the old look' > "$output"
