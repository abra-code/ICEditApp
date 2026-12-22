#!/usr/bin/env python3
"""Property lists for the tests, on any system (plutil is only on macOS).

plist_tool.py make <path> <xml1|binary1> [icon name]   writes an app's Info.plist
plist_tool.py get <path> <key>                         prints a string, nothing when absent
"""

import plistlib
import sys


def main(arguments):
    command, path = arguments[0], arguments[1]
    if command == "make":
        values = {"CFBundleIdentifier": "com.example.target"}
        if len(arguments) > 3 and arguments[3]:
            values["CFBundleIconFile"] = arguments[3]
        kind = plistlib.FMT_BINARY if arguments[2] == "binary1" else plistlib.FMT_XML
        with open(path, "wb") as f:
            plistlib.dump(values, f, fmt=kind)
        return 0
    try:
        with open(path, "rb") as f:
            print(plistlib.load(f).get(arguments[2], ""), end="")
    except (OSError, plistlib.InvalidFileException, ValueError) as error:
        print(f"UNREADABLE {error}", end="")
    return 0


sys.exit(main(sys.argv[1:]))
