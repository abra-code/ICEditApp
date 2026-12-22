"""The background settings of the Linux look: a template, its fill and its side color.

They live in the icon's linux.json, which icedit reads and writes. Until one of them
is set, an icon has no such file, and its own background is used."""

import json

from lib_icedit import *

ID_TEMPLATE = 350
ID_FILL = 351
ID_COLOR1 = 352            # HStack wrapper (show/hide)
ID_COLOR1_PICKER = 3520
ID_COLOR1_LABEL = 3521
ID_COLOR2 = 353            # HStack wrapper (show/hide)
ID_COLOR2_PICKER = 3530
ID_DIRECTION = 354
ID_SIDE = 355
ID_SIDE_COLOR = 356        # HStack wrapper (show/hide)
ID_SIDE_COLOR_PICKER = 3560
ID_READ_ONLY_NOTE = 357

FILL_ICON = "icon"         # no fill of its own: the icon's background
CUSTOM = "custom"

# Gradient directions by picker tag: title, start and stop in the tile's 0..1 box, y down.
DIRECTIONS = {
    "down": ("Top to Bottom", (0.5, 0.0), (0.5, 1.0)),
    "right": ("Left to Right", (0.0, 0.5), (1.0, 0.5)),
    "down-right": ("Diagonal Down", (0.0, 0.0), (1.0, 1.0)),
    "up-right": ("Diagonal Up", (0.0, 1.0), (1.0, 0.0)),
}


def linux_info(icon_path):
    """The icon's Linux settings as icedit reads them, or None."""
    result = run_icedit("linux_info", icon_path)
    if result.returncode != 0:
        return None
    try:
        return json.loads(result.stdout)
    except ValueError:
        return None


def templates():
    """(name, title) of each template icedit has."""
    result = run_icedit("linux_templates")
    pairs = [line.split("\t", 1) for line in result.stdout.splitlines() if "\t" in line]
    return [(name, title) for name, title in pairs]


def direction_of(fill):
    """The picker tag for a gradient's direction; CUSTOM for one the picker has not."""
    orientation = fill.get("orientation") if isinstance(fill, dict) else None
    if not isinstance(orientation, dict):
        return "down"
    try:
        ends = [(float(orientation[end]["x"]), float(orientation[end]["y"]))
                for end in ("start", "stop")]
    except (KeyError, TypeError, ValueError):
        return "down"
    for tag, (_, start, stop) in DIRECTIONS.items():
        if ends == [start, stop]:
            return tag
    return CUSTOM


def fill_type_of(info):
    """The fill picker's tag: FILL_ICON when linux.json has no fill of its own."""
    if info.get("face_fill") is None:
        return FILL_ICON
    return parse_fill(info["face_fill"])[0]


def colors_of(info):
    """The two face colors and the side color in use, as hex. A solid or automatic
    fill has one color; the side's stands in for the second, so that changing to a
    gradient starts from something sensible."""
    _, color1, color2 = parse_fill(info.get("effective_face_fill"))
    side = color_to_hex(parse_fill(info.get("effective_side_fill"))[1]) or "#000000"
    return (color_to_hex(color1) or "#FFFFFF", color_to_hex(color2 or "") or side, side)


def show_linux_rows(fill_type, side_type):
    """Show the color rows that the chosen fill and side use."""
    show_view(ID_COLOR1, fill_type in ("solid", "auto-gradient", "gradient"))
    show_view(ID_COLOR2, fill_type == "gradient")
    show_view(ID_DIRECTION, fill_type == "gradient")
    show_view(ID_SIDE_COLOR, side_type == "solid")
    set_value(ID_COLOR1_LABEL, "Start" if fill_type == "gradient" else "Color")


def populate_linux_pane(icon_path):
    """Fill the pane from the icon."""
    info = linux_info(icon_path)
    if info is None:
        set_status("The Linux settings could not be read")
        return
    set_property(ID_TEMPLATE, "options", json.dumps(
        [{"title": title, "tag": name} for name, title in templates()]))
    set_value(ID_TEMPLATE, info["template"])

    fill_type = fill_type_of(info)
    color1, color2, side_color = colors_of(info)
    direction = direction_of(info.get("effective_face_fill"))
    options = [{"title": title, "tag": tag} for tag, (title, _, _) in DIRECTIONS.items()]
    if direction == CUSTOM:
        options.append({"title": "Custom", "tag": CUSTOM})
    set_property(ID_DIRECTION, "options", json.dumps(options))
    set_value(ID_DIRECTION, direction)
    set_value(ID_FILL, fill_type)
    set_value(ID_COLOR1_PICKER, color1)
    set_value(ID_COLOR2_PICKER, color2)

    side_type = "automatic" if info.get("side_fill") is None else "solid"
    set_value(ID_SIDE, side_type)
    set_value(ID_SIDE_COLOR_PICKER, side_color)
    show_linux_rows(fill_type, side_type)

    read_only = bool(info.get("read_only"))
    for view_id in (ID_TEMPLATE, ID_FILL, ID_COLOR1_PICKER, ID_COLOR2_PICKER,
                    ID_DIRECTION, ID_SIDE, ID_SIDE_COLOR_PICKER):
        enable_view(view_id, not read_only)
    show_view(ID_READ_ONLY_NOTE, read_only)
