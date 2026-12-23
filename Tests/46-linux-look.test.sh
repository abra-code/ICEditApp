#!/bin/sh
# Tests/46-linux-look.test.sh - the Linux look: preview, background settings, and
# keeping them away from Icon Composer, which deletes them.
#
# The settings live in linux.json, read here with the system's own python rather
# than with the icedit CLI that wrote them.
#
# POSIX sh only. Validate with "sh -n", never "bash -n".
. "${OMCTEST_LIB:?set OMCTEST_LIB, or run via: appletbuilder test}"
. "$OMCTEST_TESTS/lib.test.icedit.sh"

LINUX_TEMPLATE=350
LINUX_FILL=351
LINUX_COLOR1=3520
LINUX_COLOR2=3530
LINUX_DIRECTION=354
LINUX_SIDE=355
LINUX_SIDE_COLOR=3560
LINUX_READ_ONLY_NOTE=357

choose_look() { # <tag>
    omc_control "$ID_LOOK" "$1"
    omc_run ICEdit.look.changed
}

adopt_linux_controls() {
    adopt_window_values "$LINUX_TEMPLATE" "$LINUX_FILL" "$LINUX_COLOR1" "$LINUX_COLOR2" \
        "$LINUX_DIRECTION" "$LINUX_SIDE" "$LINUX_SIDE_COLOR"
}

linux_setting() { # <key> -> compact JSON, "" when absent, NOFILE without linux.json
    /usr/bin/python3 "$TEST_HELPERS/linux_oracle.py" "$(work_icon)" "$1"
}

preview_hash() { /usr/bin/shasum -a 256 "$(ui_value "$ID_PREVIEW")" | /usr/bin/cut -d ' ' -f 1; }
is_svg() { /usr/bin/head -c 256 "$1" | /usr/bin/grep -q '<svg' && echo yes || echo no; }

open_linux_background() {
    open_sample > /dev/null
    select_background
    choose_look linux
    adopt_linux_controls
}

section "1. the Linux look previews a flat SVG and leaves the document alone"
open_sample > /dev/null
png_preview="$(ui_value "$ID_PREVIEW")"
choose_look linux
check_status "the handler succeeded"        0
check "the preview is an SVG"               "yes"           "$(is_svg "$(ui_value "$ID_PREVIEW")")"
apple_check "the old preview was deleted"         "no"            "$([ -e "$png_preview" ] && echo yes || echo no)"
check "the document is still clean"         ""              "$(dirty)"
check "no Linux settings were written"      "NOFILE"        "$(linux_setting template)"
apple_check "Open in Icon Composer is disabled"   "0"             "$(ui_enabled "$ID_BTN_COMPOSER")"
apple_check "and so is Blend"                     "0"             "$(ui_enabled "$ID_LAYER_BLEND")"
# These change the Linux drawing too, so nothing may ever have disabled them
check "Glass and Translucency are not"      "" \
    "$(ui_enabled "$ID_LAYER_GLASS")$(ui_enabled "$ID_GROUP_TRANSLUCENCY_ON")$(ui_enabled "$ID_GROUP_TRANSLUCENCY")"
choose_look 27
apple_check "27 enables them again"               "1 1"           "$(ui_enabled "$ID_BTN_COMPOSER") $(ui_enabled "$ID_LAYER_BLEND")"

section "2. Background shows the settings of the look"
open_linux_background
check "the Linux settings are shown"        "1"             "$(ui_visible "$ID_LINUX_PANE")"
apple_check "the others are not"                  "0"             "$(ui_visible "$ID_BG_PANE")"
check "the template is the default"         "rounded-tile"  "$(ui_value "$LINUX_TEMPLATE")"
check "the fill is the icon's"              "icon"          "$(ui_value "$LINUX_FILL")"
check "the side is automatic"               "automatic"     "$(ui_value "$LINUX_SIDE")"
choose_look 27
apple_check "27 brings the icon's settings back"  "1 0"           "$(ui_visible "$ID_BG_PANE") $(ui_visible "$ID_LINUX_PANE")"
apple_check "filled in"                           "auto-gradient" "$(ui_value "$ID_BG_FILL")"

section "3. applying untouched settings writes nothing"
open_linux_background
omc_run ICEdit.linux.apply
check_status "the handler succeeded"        0
check "no file was made"                    "NOFILE"        "$(linux_setting template)"
check "the document is still clean"         ""              "$(dirty)"

section "4. template, gradient, direction and side reach linux.json and the preview"
open_linux_background
icon_json_before="$(/usr/bin/shasum -a 256 < "$(work_icon)/icon.json")"
picture="$(preview_hash)"
omc_control "$LINUX_TEMPLATE" "circle-tile"
omc_run ICEdit.linux.apply
check "the template is set"                 '"circle-tile"' "$(linux_setting template)"
check "nothing else is"                     ""              "$(linux_setting face-fill)"
check "the document has changes"            "1"             "$(dirty)"
check "the picture changed"                 "yes"           "$([ "$(preview_hash)" != "$picture" ] && echo yes || echo no)"
adopt_linux_controls
omc_control "$LINUX_FILL" "gradient"
omc_run ICEdit.linux.apply
check "a gradient starts as the icon's automatic one" "#3DA5FF #0088FF" \
    "$(ui_value "$LINUX_COLOR1") $(ui_value "$LINUX_COLOR2")"
adopt_linux_controls
omc_control "$LINUX_COLOR1" "#FF0000"
omc_control "$LINUX_COLOR2" "#0000FF"
omc_control "$LINUX_DIRECTION" "down-right"
omc_run ICEdit.linux.apply
check "the gradient is set"                 "yes" \
    "$(linux_setting face-fill | /usr/bin/grep -q 'linear-gradient' && echo yes || echo no)"
check "corner to corner"                    "0 0 1 1"       "$(linux_setting direction)"
check "the pane reads it back"              "gradient down-right #FF0000 #0000FF" \
    "$(ui_value "$LINUX_FILL") $(ui_value "$LINUX_DIRECTION") $(ui_value "$LINUX_COLOR1") $(ui_value "$LINUX_COLOR2")"
adopt_linux_controls
omc_control "$LINUX_SIDE" "solid"
omc_control "$LINUX_SIDE_COLOR" "#00FF00"
omc_run ICEdit.linux.apply
check "the side is set"                     "yes" \
    "$(linux_setting side-fill | /usr/bin/grep -q 'solid' && echo yes || echo no)"
adopt_linux_controls
omc_control "$LINUX_FILL" "icon"
omc_control "$LINUX_SIDE" "automatic"
omc_run ICEdit.linux.apply
check "both can be taken back"              ""              "$(linux_setting face-fill)$(linux_setting side-fill)"
check "icon.json was never touched"         "$icon_json_before" "$(/usr/bin/shasum -a 256 < "$(work_icon)/icon.json")"

section "5. the settings are saved with the icon, and an outside change is noticed"
saved="$(original)"
omc_run ICEdit.save
check_exists "Save wrote them"              "$saved/linux.json"
check "the document is clean"               ""              "$(dirty)"
omc_run ICEdit.window.activated
check "our own save is not a change"        ""              "$(ui_value "$ID_STATUS" | /usr/bin/grep Reloaded)"
/bin/rm "$saved/linux.json"
omc_run ICEdit.window.activated
check "losing linux.json is"                "Reloaded (changed externally)" "$(ui_value "$ID_STATUS")"

section "5b. after a reload the pane that is shown can be changed"
open_sample > /dev/null
choose_look linux
select_layer Circle
edit_original_behind_the_app Intruder
omc_run ICEdit.window.activated
check "the Linux settings are shown"        "1"             "$(ui_visible "$ID_LINUX_PANE")"
adopt_linux_controls
omc_control "$LINUX_TEMPLATE" "circle-tile"
omc_run ICEdit.linux.apply
check "and a change is applied"             '"circle-tile"' "$(linux_setting template)"

section "6. a newer linux.json is shown but not changed"
open_sample > /dev/null
printf '{"version": 99, "template": "circle-tile"}' > "$(work_icon)/linux.json"
select_background
choose_look linux
check "the note says so"                    "1"             "$(ui_visible "$LINUX_READ_ONLY_NOTE")"
check "the controls are disabled"           "0"             "$(ui_enabled "$LINUX_FILL")"
adopt_linux_controls
omc_control "$LINUX_FILL" "solid"
omc_run ICEdit.linux.apply
check "the file is as it was"               '{"version": 99, "template": "circle-tile"}' "$(/bin/cat "$(work_icon)/linux.json")"

if on_apple; then # the sections below need what only macOS has

section "7. what the Linux look leaves out is said for as long as it is true"
open_sample > /dev/null
choose_look linux
check "nothing to say"                      "0"             "$(ui_visible "$ID_LINUX_NOTE")"
choose_look 27
select_layer Circle
adopt_layer_controls
omc_control "$ID_LAYER_BLEND" "multiply"
omc_run ICEdit.settings.apply
choose_look linux
check "a blend mode is"                     "1"             "$(ui_visible "$ID_LINUX_NOTE")"
check "with the layer's name"               "yes" \
    "$(ui_value "$ID_LINUX_NOTE" | /usr/bin/grep -q Circle && echo yes || echo no)"
choose_look 27
check "27 draws it, so the note goes"       "0"             "$(ui_visible "$ID_LINUX_NOTE")"

section "8. Icon Composer is opened only after a warning"
intercept_open
open_sample > /dev/null
printf '{"version": 1, "template": "circle-tile"}' > "$(original)/linux.json"
printf '{"version": 1}' > "$(original)/linux.json"
omc_run ICEdit.open.in.composer
check "a file with no setting needs no warning" "1"         "$(opens_count)"
opens_reset
printf '{"version": 1, "template": "circle-tile"}' > "$(original)/linux.json"
alert_answer 1
omc_run ICEdit.open.in.composer
check "Cancel opens nothing"                "0"             "$(opens_count)"
alert_answer 0
omc_run ICEdit.open.in.composer
check "Open Anyway opens it"                "1"             "$(opens_count)"
choose_look linux
opens_reset
omc_run ICEdit.open.in.composer
check "the Linux look never does"           "0"             "$(opens_count)"

fi

section "9. a symbol added from a picker is drawn in the document's look"
# The picker has a window of its own; the look it must read is the document's.
open_sample > /dev/null
choose_look linux
omc_child_sheet MaterialSymbols
check "the picker window has no look"       "" \
    "$("$OMC_OMC_SUPPORT_PATH/pasteboard" "icedit_look_$OMC_ACTIONUI_WINDOW_UUID" get 2>/dev/null)"
pick_symbol ICEdit.materialsymbols.select "home"
pick_symbol ICEdit.materialsymbols.add "home"
check_status "the handler succeeded"        0
check "the document's preview is an SVG"    "yes" \
    "$(is_svg "$(ui_value "$ID_PREVIEW" "$OMC_PARENT_DIALOG_GUID")")"
omc_leave_sheet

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
