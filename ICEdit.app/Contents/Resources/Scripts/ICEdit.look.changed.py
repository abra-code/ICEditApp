#!/usr/bin/env python3
"""The look picker over the preview changed: draw the icon in the chosen look.

A look is a way of drawing the same document, so nothing in the document changes
and it is not marked as having unsaved changes. Icon Composer keeps its own choice
out of the .icon in the same way."""

import os
import sys

sys.path.insert(0, os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                                "Contents/Resources/Scripts"))
from lib_icedit import *

log("=== ICEdit.look.changed.py ===")

look = get_env_value(ID_LOOK)
if look not in LOOKS or look == get_look():
    sys.exit(0)

set_look(look)
apply_look_to_controls()
if is_bg_selected():
    show_bg_pane()
    if look != LINUX_LOOK:
        populate_bg_pane(load_icon_json(get_icon_path()))
icon_path = get_icon_path()
if icon_path:
    render_preview(icon_path)

log("=== ICEdit.look.changed.py done ===")
