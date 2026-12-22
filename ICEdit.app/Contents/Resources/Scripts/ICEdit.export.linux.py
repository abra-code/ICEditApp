#!/usr/bin/env python3
"""Export the icon as the flat SVG a Linux desktop shows: '{name}.svg' in the
user-chosen folder. It is composed from the working copy, as the preview is, so
unsaved changes are in it."""

import os
import sys
import subprocess

sys.path.insert(0, os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                                "Contents/Resources/Scripts"))
from lib_icedit import *

log("=== ICEdit.export.linux.py ===")

dest_dir = os.environ.get("OMC_DLG_CHOOSE_FOLDER_PATH", "").strip()
if not dest_dir:
    set_status("Export canceled")
    sys.exit(0)

icon_path = get_icon_path()
if not icon_path:
    set_status("No icon to export")
    sys.exit(1)

document = get_original_icon_path() or icon_path
svg_name = (os.path.splitext(os.path.basename(document))[0] or "Untitled") + ".svg"
svg_path = os.path.join(dest_dir, svg_name)

if os.path.lexists(svg_path):
    r = subprocess.run([
        ALERT_TOOL,
        "--level", "caution",
        "--title", "Replace Existing File?",
        "--ok", "Replace",
        "--cancel", "Cancel",
        f"\"{svg_name}\" already exists in {os.path.basename(dest_dir)}."
    ], capture_output=False)
    if r.returncode != 0:
        set_status("Export canceled")
        sys.exit(0)

result = run_icedit("compose_linux", icon_path, "--output", svg_path)
if result.returncode != 0:
    set_status("Export failed: " + command_error(result, "the icon could not be composed"))
    sys.exit(1)
set_status(f"Exported {svg_name}")

log("=== ICEdit.export.linux.py done ===")
