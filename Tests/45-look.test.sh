#!/bin/sh
# Tests/45-look.test.sh - the look picker over the preview.
#
# A look is how the preview is drawn, never part of the document: Icon Composer
# keeps its own choice out of the .icon too. So every section here asks two
# things, whether the picture changed and whether the document did not.
#
# POSIX sh only. Validate with "sh -n", never "bash -n".
. "${OMCTEST_LIB:?set OMCTEST_LIB, or run via: appletbuilder test}"
. "$OMCTEST_TESTS/lib.test.icedit.sh"

choose_look() { # <tag>
    omc_control "$ID_LOOK" "$1"
    omc_run ICEdit.look.changed
}

preview_hash() { /usr/bin/shasum -a 256 "$(ui_value "$ID_PREVIEW")" | /usr/bin/cut -d ' ' -f 1; }

if ! on_apple; then
    section "on Linux there is one look, and no Icon Composer to ask for another"
    open_sample > /dev/null
    check "it is the Linux look"            "['linux']"     "$(icedit_eval 'sorted(LOOKS)')"
    check "nothing else is looked for"      "None None"     "$(icedit_eval 'f"{ICTOOL} {find_icon_composer()}"')"
    before="$(preview_hash)"
    choose_look 27
    check "asking for 27 changes nothing"   "$before"       "$(preview_hash)"
    omctest_end
    exit
fi

section "1. a document opens in the 27 look"
open_sample > /dev/null
check "the picker shows it"                 "27"            "$(ui_value "$ID_LOOK")"
check_exists "and a preview was drawn"      "$(ui_value "$ID_PREVIEW")"
hash_27="$(preview_hash)"

section "2. choosing 26 draws a different picture of the same document"
json_before="$(/usr/bin/shasum -a 256 < "$(work_icon)/icon.json")"
choose_look 26
check_status "the handler succeeded"        0
check "the look is remembered"              "26"            "$(pb_get look)"
hash_26="$(preview_hash)"
check "the picture is another one"          "yes" \
    "$([ -n "$hash_26" ] && [ "$hash_26" != "$hash_27" ] && echo yes || echo no)"
check "icon.json is byte-identical"         "$json_before"  "$(/usr/bin/shasum -a 256 < "$(work_icon)/icon.json")"
check "the document is still clean"         ""              "$(dirty)"

section "3. later edits are drawn in the chosen look, and 27 comes back the same"
omc_run ICEdit.window.activated
check "the look outlives other handlers"    "26"            "$(pb_get look)"
choose_look 27
check "27 is the picture from the start"    "$hash_27"      "$(preview_hash)"

section "4. choosing the current look, or an unknown one, draws nothing"
preview_before="$(ui_value "$ID_PREVIEW")"
choose_look 27
check "the preview file is the same one"    "$preview_before" "$(ui_value "$ID_PREVIEW")"
choose_look 99
check_status "an unknown look is ignored"   0
check "and not remembered"                  "27"            "$(pb_get look)"

section "5. an ictool that knows no looks still gives a preview, and says so"
ICEDIT_ICTOOL="$TEST_HELPERS/old-ictool.sh"
export ICEDIT_ICTOOL
choose_look 26
check_status "the handler succeeded"        0
check "its own look is shown"               "old look"      "$(/bin/cat "$(ui_value "$ID_PREVIEW")")"
check "the status line says why"            "This Icon Composer cannot draw the 26 look - showing its own" \
    "$(ui_value "$ID_STATUS")"
unset ICEDIT_ICTOOL

section "6. a picture drawn in a look that was changed meanwhile is not shown"
# Two quick picks run two handlers side by side, and the slower render lands last.
choose_look 27
preview_before="$(ui_value "$ID_PREVIEW")"
ICEDIT_ICTOOL="$TEST_HELPERS/look-switching-ictool.sh"
ICEDIT_TEST_NEXT_LOOK=27
export ICEDIT_ICTOOL ICEDIT_TEST_NEXT_LOOK
choose_look 26
check_status "the handler succeeded"        0
check "the look is the later choice"        "27"            "$(pb_get look)"
check "the preview was left to that one"    "$preview_before" "$(ui_value "$ID_PREVIEW")"
check_exists "and its file is still there"  "$preview_before"
unset ICEDIT_ICTOOL ICEDIT_TEST_NEXT_LOOK

section "7. closing the window forgets its look"
omc_run ICEdit.window.close
check "nothing is left behind"              ""              "$(pb_get look)"


section "cumulative: the window never wrote to a view id it does not declare"
# unknown_ids.log accumulates across the whole file, so this one assertion covers
# every section above it. The line before it is its positive control: if the
# bundle's id extraction had produced nothing the detector would be silently
# inert, and the assertion could not fail.
check "the id set was extracted"              "yes"         "$([ -s "$OMCTEST_UI/known_ids.txt" ] && echo yes || echo no)"
check "no undeclared ids"                     ""            "$(ui_unknown_writes)"
check "no bare value clobbered a table"       ""            "$(ui_suspect_writes)"
check "no malformed omc_dialog_control calls" ""            "$(ui_errors)"

omctest_end
