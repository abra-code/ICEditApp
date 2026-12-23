#!/usr/bin/env python3
"""Apply the Linux look's background settings to the icon."""

import os
import sys

sys.path.insert(0, os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                                "Contents/Resources/Scripts"))
from lib_linuxlook import *

log("=== ICEdit.linux.apply.py ===")

icon_path = get_icon_path()
if not icon_path or not is_bg_selected() or get_look() != LINUX_LOOK:
    sys.exit(0)
info = linux_info(icon_path)
if info is None or info.get("read_only"):
    sys.exit(0)

template = get_env_value(ID_TEMPLATE)
fill_type = get_env_value(ID_FILL)
color1 = get_env_value(ID_COLOR1_PICKER)
color2 = get_env_value(ID_COLOR2_PICKER)
direction = get_env_value(ID_DIRECTION)
side_type = get_env_value(ID_SIDE)
side_color = get_env_value(ID_SIDE_COLOR_PICKER)

old_type = fill_type_of(info)
old_color1, old_color2, old_side_color = colors_of(info)
old_direction = direction_of(info.get("effective_face_fill"))
# The kind of the fill in use: without one of its own it is the icon's, whose gradient is kept.
color1, color2 = colors_for_kind(ID_FILL, fill_type, parse_fill(info.get("effective_face_fill"))[0],
                                 color1, color2)

# Only what differs from the icon is written: every control's value arrives on each
# change, and an untouched one must not become a setting.
commands = []
if template and template != info["template"]:
    commands.append(["set_linux_template", icon_path, template])

if fill_type == FILL_ICON:
    if old_type != FILL_ICON:
        commands.append(["set_linux_fill", icon_path, FILL_ICON])
elif fill_type in ("solid", "auto-gradient") and color1:
    if fill_type != old_type or color1 != old_color1:
        commands.append(["set_linux_fill", icon_path, fill_type, color1])
elif fill_type == "gradient" and color1 and color2:
    if (fill_type, color1, color2, direction) != (old_type, old_color1, old_color2, old_direction):
        command = ["set_linux_fill", icon_path, "gradient", color1, "--color2", color2]
        if direction in DIRECTIONS:
            _, start, stop = DIRECTIONS[direction]
        else:
            # A direction the picker has no name for stays as it is.
            face = info["effective_face_fill"]
            orientation = face.get("orientation") if isinstance(face, dict) else None
            if direction_of(face) != CUSTOM:
                sys.exit(0)  # the pane is of an older state of the icon
            start, stop = [(orientation[end]["x"], orientation[end]["y"]) for end in ("start", "stop")]
        command += [f"--start={start[0]},{start[1]}", f"--stop={stop[0]},{stop[1]}"]
        commands.append(command)

if side_type == "automatic":
    if info.get("side_fill") is not None:
        commands.append(["set_linux_side", icon_path, "automatic"])
elif side_type == "solid" and side_color:
    if info.get("side_fill") is None or side_color != old_side_color:
        commands.append(["set_linux_side", icon_path, "solid", side_color])

error = ""
applied = False
for command in commands:
    result = run_icedit(*command)
    if result.returncode != 0:
        error = command_error(result, "The Linux settings could not be changed")
        break
    applied = True

show_linux_rows(fill_type, side_type)
if applied:
    mark_dirty()
    # A new fill can change the automatic side, and with it the colors not shown now.
    populate_linux_pane(icon_path)
    if render_preview(icon_path) and not error:
        set_status("Settings applied")
if error:
    set_status(error)

log("=== ICEdit.linux.apply.py done ===")
