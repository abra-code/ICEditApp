#!/bin/sh
# Tests/75-linux-export.test.sh - the Linux icon's two ways out: an SVG in a folder,
# and an SVG inside an app, where the app's Mac icon must stay as it was.
#
# POSIX sh only. Validate with "sh -n", never "bash -n".
. "${OMCTEST_LIB:?set OMCTEST_LIB, or run via: appletbuilder test}"
. "$OMCTEST_TESTS/lib.test.icedit.sh"

make_app() { # <plist format> [icon name] -> prints the path
    local app_path="$OMCTEST_WORK/Target.app"
    /bin/rm -rf "$app_path"
    /bin/mkdir -p "$app_path/Contents/Resources"
    /usr/bin/python3 "$TEST_HELPERS/plist_tool.py" make "$app_path/Contents/Info.plist" "$1" "$2"
    printf '%s' "$app_path"
}

plist_value() { /usr/bin/python3 "$TEST_HELPERS/plist_tool.py" get "$1/Contents/Info.plist" "$2"; }
icon_name() { plist_value "$1" CFBundleIconFile; }
resources() { /bin/ls "$1/Contents/Resources" | /usr/bin/tr '\n' ' '; }
checksum() { /usr/bin/shasum -a 256 < "$1"; }
is_svg() { /usr/bin/head -c 256 "$1" | /usr/bin/grep -q '<svg' && echo yes || echo no; }

export_linux() { omc_dialog_answer choose_folder "$1"; omc_run ICEdit.export.linux; }
install_linux() { omc_dialog_answer choose_object "$1"; omc_run ICEdit.install.linux; }

section "1. export writes the previewed file, unsaved changes included"
folder="$OMCTEST_WORK/exports"
/bin/mkdir -p "$folder"
open_sample > /dev/null
omc_control "$ID_LOOK" linux
omc_run ICEdit.look.changed
export_linux "$folder"
check_status "the handler succeeded"        0
check "it is the preview, byte for byte"    "$(checksum "$(ui_value "$ID_PREVIEW")")" "$(checksum "$folder/Sample.svg")"
check "and the status line says so"         "Exported Sample.svg" "$(ui_value "$ID_STATUS")"

section "2. an existing file is replaced only after asking"
printf 'mine' > "$folder/Sample.svg"
alert_answer 1
export_linux "$folder"
check "Cancel keeps it"                     "mine"          "$(/bin/cat "$folder/Sample.svg")"
alert_answer 0
export_linux "$folder"
check "Replace writes it"                   "yes"           "$(is_svg "$folder/Sample.svg")"
export_linux ""
check "no folder exports nothing"           "Export canceled" "$(ui_value "$ID_STATUS")"

section "3. an app keeps its Mac icon and its Info.plist"
app="$(make_app xml1 AppIcon)"
printf 'mac icon' > "$app/Contents/Resources/AppIcon.icns"
plist_before="$(checksum "$app/Contents/Info.plist")"
install_linux "$app"
check_status "the handler succeeded"        0
check "the SVG has the app's icon name"     "AppIcon.icns AppIcon.svg " "$(resources "$app")"
check "it is an SVG"                        "yes"           "$(is_svg "$app/Contents/Resources/AppIcon.svg")"
check "the Mac icon is untouched"           "mac icon"      "$(/bin/cat "$app/Contents/Resources/AppIcon.icns")"
check "so is Info.plist"                    "$plist_before" "$(checksum "$app/Contents/Info.plist")"
printf 'mine' > "$app/Contents/Resources/AppIcon.svg"
alert_answer 1
install_linux "$app"
check "an SVG there is kept on Cancel"      "mine"          "$(/bin/cat "$app/Contents/Resources/AppIcon.svg")"

section "4. a name with .icns gives the same SVG name"
app="$(make_app xml1 AppIcon.icns)"
install_linux "$app"
check "AppIcon.svg"                         "AppIcon.svg "  "$(resources "$app")"
check "the setting is untouched"            "AppIcon.icns"  "$(icon_name "$app")"

section "5. an app with no icon gets the setting, in the format its plist has"
app="$(make_app binary1)"
install_linux "$app"
check "the icon is named after the document" "Sample"       "$(icon_name "$app")"
check "the SVG is there"                    "Sample.svg "   "$(resources "$app")"
check "the plist is still binary"           "bplist"        "$(/usr/bin/head -c 6 "$app/Contents/Info.plist")"
check "with its other keys"                 "com.example.target" \
    "$(plist_value "$app" CFBundleIdentifier)"
check "and no temporary file is left"       "Info.plist Resources " "$(/bin/ls -A "$app/Contents" | /usr/bin/tr '\n' ' ')"

section "6. what cannot be installed into is refused and left alone"
app="$(make_app xml1 AppIcon.png)"
install_linux "$app"
check_status "a PNG named outright"         1
check "nothing was added"                   ""              "$(resources "$app")"
app="$(make_app xml1 ../../elsewhere)"
install_linux "$app"
check_status "a name leading outside"       1
check "nothing was written there"           "no"            "$([ -e "$OMCTEST_WORK/Target.app/elsewhere.svg" ] && echo yes || echo no)"
printf 'not a plist' > "$app/Contents/Info.plist"
install_linux "$app"
check_status "a damaged Info.plist"         1
check "it is as it was"                     "not a plist"   "$(/bin/cat "$app/Contents/Info.plist")"
install_linux "$folder"
check_status "a plain folder"               1

section "7. an app chosen as a folder takes the icon too"
app="$(make_app xml1 AppIcon)"
omc_dialog_answer choose_folder "$app"
omc_run ICEdit.install.linux.folder
check_status "the handler succeeded"        0
check "the SVG is there"                    "AppIcon.svg "  "$(resources "$app")"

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
