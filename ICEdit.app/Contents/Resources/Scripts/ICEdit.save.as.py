#!/usr/bin/env python3
"""Save As — invoked after OMC's Save As dialog provides the path."""

import os
import sys
import subprocess

sys.path.insert(0, os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                                "Contents/Resources/Scripts"))
from lib_icedit import *

log("=== ICEdit.save.as.py ===")

dest_path = os.environ.get("OMC_DLG_SAVE_AS_PATH", "")
log(f"OMC_DLG_SAVE_AS_PATH = '{dest_path}'")

closing = pb_get(PB_CLOSE_AFTER_SAVE) == "1"

if not dest_path:
    log("Save As cancelled")
    if closing:
        cleanup_state()
    else:
        set_status("Save cancelled")
    sys.exit(0)

dest_path, replaces = save_destination(dest_path)
replace = True
if replaces:
    r = subprocess.run([
        ALERT_TOOL,
        "--level", "caution",
        "--title", "Replace Existing Icon?",
        "--ok", "Replace",
        "--cancel", "Cancel",
        f"\"{os.path.basename(dest_path)}\" already exists and will be replaced."
    ], capture_output=False)
    replace = r.returncode == 0
    if not replace and not closing:
        set_status("Save canceled")
        sys.exit(0)

# A closing window cannot ask again: declining is handled below as a save that did not
# happen, which keeps the changes.
dest = save_icon_to(dest_path) if replace else None
if dest:
    if closing:
        cleanup_state()
    else:
        # Normal Save As — remember the original path and update UI
        pb_set(PB_ORIGINAL_ICON_PATH, dest)
        mark_clean()
        store_original_hash()
        if ON_LINUX:
            set_window_title(os.path.basename(dest))
        else:
            subprocess.run([DIALOG_TOOL, WINDOW_UUID, "omc_window", "omc_invoke",
                            "setTitleWithRepresentedFilename:", dest],
                           capture_output=True)
        set_status(f"Saved {os.path.basename(dest)}")
else:
    if closing:
        # Same rule as ICEdit.window.close: a save the user asked for that did
        # not happen must not take the working copy with it. The window is
        # closing, so an alert is the only thing that can reach them.
        subprocess.run([
                ALERT_TOOL,
                "--level", "critical",
                "--title", "Could Not Save",
                "--ok", "OK",
                f"The icon could not be saved to \u201c{os.path.basename(dest_path)}\u201d, "
                f"so the changes have been left in:\n\n{get_icon_path()}"
        ], capture_output=False)
    else:
        set_status("Save failed")

log("=== ICEdit.save.as.py done ===")
