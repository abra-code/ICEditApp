#!/usr/bin/env python3
"""Put the icon into a chosen .app bundle as its Linux icon.

CFBundleIconFile names an app's icon without an extension: macOS looks for
<name>.icns and a Linux desktop for <name>.svg. So the SVG goes beside the .icns
under the name the app already uses, and the icon macOS shows stays as it is. The
setting is written only for an app that has none."""

import os
import sys
import plistlib
import subprocess
import tempfile

sys.path.insert(0, os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                                "Contents/Resources/Scripts"))
from lib_icedit import *

log("=== ICEdit.install.linux.py ===")


def fail(message):
    set_status(message)
    sys.exit(1)


def write_plist(path, info, plist_format):
    """Replace a property list in one step, so that a failed write leaves the old one."""
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".Info.")
    try:
        with os.fdopen(handle, "wb") as f:
            plistlib.dump(info, f, fmt=plist_format, sort_keys=False)
        os.chmod(temporary, os.stat(path).st_mode & 0o777)
        os.replace(temporary, path)
    except BaseException:
        os.remove(temporary)
        raise


app_path = os.environ.get("OMC_DLG_CHOOSE_OBJECT_PATH", "").strip().rstrip("/")
if not app_path:
    set_status("Install canceled")
    sys.exit(0)

file_name = os.path.basename(app_path)
app_name = os.path.splitext(file_name)[0]
if not app_path.endswith(".app") or not os.path.isdir(app_path):
    subprocess.run([
        ALERT_TOOL,
        "--level", "critical",
        "--title", "Not an App Bundle",
        "--ok", "OK",
        f"\"{file_name}\" is not a .app bundle. Installation cannot be performed."
    ], capture_output=False)
    fail("Install failed: not a .app bundle")

icon_path = get_icon_path()
if not icon_path:
    fail("No icon to install")

resources_dir = os.path.join(app_path, "Contents", "Resources")
info_plist = os.path.join(app_path, "Contents", "Info.plist")
if not os.path.isdir(resources_dir):
    fail(f"No Contents/Resources in {file_name}")
if not os.path.isfile(info_plist):
    fail(f"No Info.plist in {file_name}")

try:
    with open(info_plist, "rb") as f:
        plist_data = f.read()
    info = plistlib.loads(plist_data)
    named = info.get("CFBundleIconFile") or ""
    if not isinstance(named, str):
        raise ValueError("CFBundleIconFile is not text")
except Exception as error:
    log(f"Info.plist: {error}")
    fail(f"The Info.plist in {file_name} cannot be read")

base, extension = os.path.splitext(named)
if extension.lower() not in (".icns", ".svg", ".png"):
    base, extension = named, ""
if extension.lower() == ".png":
    # Linux takes the named file first, so an SVG beside it would never be shown.
    fail(f"{app_name} names {named} as its icon - remove .png there first")
if "/" in base:
    fail(f"{app_name} names an icon outside its Resources folder")
name_is_new = not base
if name_is_new:
    document = get_original_icon_path() or icon_path
    base = os.path.splitext(os.path.basename(document))[0] or "Untitled"

svg_name = named if extension.lower() == ".svg" else base + ".svg"
svg_path = os.path.join(resources_dir, svg_name)
if os.path.lexists(svg_path):
    r = subprocess.run([
        ALERT_TOOL,
        "--level", "caution",
        "--title", "Replace Existing Icon?",
        "--ok", "Replace",
        "--cancel", "Cancel",
        f"\"{svg_name}\" in {app_name} will be replaced."
    ], capture_output=False)
    if r.returncode != 0:
        set_status("Install canceled")
        sys.exit(0)

result = run_icedit("compose_linux", icon_path, "--output", svg_path)
if result.returncode != 0:
    fail("Install failed: " + command_error(result, "the icon could not be composed"))

if name_is_new:
    info["CFBundleIconFile"] = base
    binary = plist_data.startswith(b"bplist")
    try:
        write_plist(info_plist, info, plistlib.FMT_BINARY if binary else plistlib.FMT_XML)
    except OSError as error:
        log(f"Info.plist: {error}")
        fail(f"{svg_name} was added, but the Info.plist in {file_name} could not be changed")

set_status(f"Installed into {app_name}: {svg_name}")

log("=== ICEdit.install.linux.py done ===")
