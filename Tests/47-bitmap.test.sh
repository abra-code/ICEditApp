#!/bin/sh
# Tests/47-bitmap.test.sh - PNG and JPEG files as the Linux look reads them.
#
# icon_editor/bitmap.py reads these files itself, with no image library. Here it
# reads files whose pixels are known: check_bitmap.py writes them.
#
# POSIX sh only. Validate with "sh -n", never "bash -n".
. "${OMCTEST_LIB:?set OMCTEST_LIB, or run via: appletbuilder test}"
. "$OMCTEST_TESTS/lib.test.icedit.sh"

bitmap_check() { # <check> [python, default the system's] -> "ok <count>" or what was wrong
    "${2:-/usr/bin/python3}" "$TEST_HELPERS/check_bitmap.py" \
        "$OMC_APP_BUNDLE_PATH/Contents/Helpers/icedit" "$1" 2>&1
}

section "1. transparency"
check "every form of PNG"                   "ok 150"        "$(bitmap_check alpha)"
check "opaque pictures have none"           "ok 3"          "$(bitmap_check opaque)"
check "damaged files are refused"           "ok"            "$(bitmap_check damaged | /usr/bin/cut -d ' ' -f 1)"

section "2. what is kept of a file"
check "a copy without metadata"             "ok 3"          "$(bitmap_check copy)"
check "the orientation"                     "ok 40"         "$(bitmap_check turned)"

section "3. other colors"
check "the see-through shape stays"         "ok 5"          "$(bitmap_check colored)"

# Pillow is only a second opinion on the files written for section 1.
section "4. Pillow reads the same"
pillow_result="$(bitmap_check pillow /usr/local/bin/python3)"
[ -x /usr/local/bin/python3 ] || pillow_result=skipped
if [ "$pillow_result" = skipped ]; then
    printf 'skipped: /usr/local/bin/python3 has no Pillow\n'
else
    check "the same transparency"           "ok 110"        "$pillow_result"
fi

omctest_end
