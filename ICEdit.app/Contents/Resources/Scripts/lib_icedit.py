"""Shared helpers for ICEdit OMC scripts."""

import os
import sys
import json
import subprocess

# Per-user scratch directory ($TMPDIR on macOS, e.g. /var/folders/.../T), not the
# world-writable /tmp. Falls back to /tmp when $TMPDIR is unset. All ICEdit scripts
# derive scratch paths from $TMPDIR the same way so shared files (working copy,
# preview PNGs, symbol SVGs) resolve to the same location across script invocations.
SCRATCH_DIR = os.environ.get("TMPDIR", "/tmp").rstrip("/")

# OMC environment
SUPPORT_PATH = os.environ.get("OMC_OMC_SUPPORT_PATH", "")
APP_BUNDLE = os.environ.get("OMC_APP_BUNDLE_PATH", "")
WINDOW_UUID = os.environ.get("OMC_ACTIONUI_WINDOW_UUID", "")
PARENT_UUID = os.environ.get("OMC_PARENT_DIALOG_GUID", "")
CMD_GUID = os.environ.get("OMC_CURRENT_COMMAND_GUID", "")

# The document window UUID — parent if running in a child dialog, else self
DOCUMENT_UUID = PARENT_UUID or WINDOW_UUID

DIALOG_TOOL = os.path.join(SUPPORT_PATH, "omc_dialog_control")
NEXT_CMD = os.path.join(SUPPORT_PATH, "omc_next_command")
PASTEBOARD_TOOL = os.path.join(SUPPORT_PATH, "pasteboard")
PYTHON3 = os.path.join(APP_BUNDLE, "Contents/Library/Python/bin/python3")

# Icon Composer and Xcode are for macOS only. On Linux ICEdit has one look, its own, and
# its window has no controls for Apple's rendering ("type:apple" in ICEdit.json).
ON_LINUX = sys.platform.startswith("linux")


def find_icon_composer():
    """Find Icon Composer.app in common locations, or None if it is not here.

    $ICEDIT_ICTOOL names the tool outright and is used as given. It is honored
    even when it points at nothing, rather than falling back to the search: an
    override that is wrong should behave as "that is your ictool and it is not
    there", because silently rendering with a different tool than the one asked
    for is the failure that is hardest to notice. That also gives the tests the
    only seam they have for the not-installed branch, which is otherwise decided
    by the real filesystem at import time and so unreachable from a test."""
    if ON_LINUX:
        return None
    override = os.environ.get("ICEDIT_ICTOOL")
    if override is not None:
        return override if os.path.isfile(override) else None

    search_paths = [
        "/Applications/Icon Composer.app",
        "/Applications/Xcode.app/Contents/Applications/Icon Composer.app",
    ]
    # Try xcode-select to find the active Xcode installation
    try:
        r = subprocess.run(["xcode-select", "-p"], capture_output=True, text=True)
        if r.returncode == 0:
            dev_path = r.stdout.strip()
            # Strip trailing /Developer to get Xcode.app/Contents
            if dev_path.endswith("/Developer"):
                xcode_contents = dev_path[:-len("/Developer")]
                search_paths.append(
                    os.path.join(xcode_contents, "Applications/Icon Composer.app"))
    except (OSError, FileNotFoundError):
        pass
    for path in search_paths:
        ictool = os.path.join(path, "Contents/Executables/ictool")
        if os.path.isfile(ictool):
            return ictool
    return None


ICTOOL = find_icon_composer()


def find_actool():
    """Return the path to actool via xcrun, or None if Xcode is not installed."""
    if ON_LINUX:
        return None
    try:
        r = subprocess.run(["xcrun", "-find", "actool"],
                           capture_output=True, text=True)
        if r.returncode == 0:
            path = r.stdout.strip()
            if path and os.path.isfile(path):
                return path
    except (OSError, FileNotFoundError):
        pass
    return None


ACTOOL = find_actool()
HELPERS_DIR = os.path.join(APP_BUNDLE, "Contents/Helpers")
ICEDIT_TOOL = os.path.join(HELPERS_DIR, "icedit", "icedit")

# Pasteboard keys (keyed by document window UUID so child dialogs share state)
PB_ICON_PATH = f"icedit_icon_path_{DOCUMENT_UUID}"           # working copy (temp)
PB_ORIGINAL_ICON_PATH = f"icedit_original_path_{DOCUMENT_UUID}"  # original on disk (empty for new)
PB_SELECTED_LAYER = f"icedit_selected_layer_{DOCUMENT_UUID}"
PB_SELECTED_TYPE = f"icedit_selected_type_{DOCUMENT_UUID}"    # TYPE_LAYER, TYPE_GROUP, or TYPE_BG
PB_DIRTY = f"icedit_dirty_{DOCUMENT_UUID}"                    # "1" if working copy has unsaved changes
PB_PREVIEW_BLOCKED = f"icedit_preview_blocked_{DOCUMENT_UUID}"  # "1" while the No Preview notice is up
PB_ORIGINAL_HASH = f"icedit_original_hash_{DOCUMENT_UUID}"    # document_hash of the original at load/save time
PB_LOOK = f"icedit_look_{DOCUMENT_UUID}"                      # one of LOOKS; empty means DEFAULT_LOOK
PB_CLOSE_AFTER_SAVE = f"icedit_close_after_save_{DOCUMENT_UUID}"  # "1" if save.as was triggered from window close

# View IDs
ID_LAYER_LIST = 100
ID_BTN_ADD = 101
ID_BTN_REMOVE = 102
ID_PREVIEW = 200
ID_PREVIEW_NOTICE = 201     # shown only when Icon Composer is absent
ID_LOOK = 202
ID_BTN_COMPOSER = 203
ID_LINUX_NOTE = 204          # what the Linux look leaves out; hidden when nothing
ID_STATUS = 399
ID_BG_FILL = 301
ID_BG_COLOR1 = 302          # HStack wrapper (show/hide)
ID_BG_COLOR1_PICKER = 3020  # actual ColorPicker (set/get value)
ID_BG_COLOR1_LABEL = 3021   # Text label
ID_BG_COLOR2 = 303          # HStack wrapper (show/hide)
ID_BG_COLOR2_PICKER = 3030  # actual ColorPicker (set/get value)
ID_BG_COLOR2_LABEL = 3031   # Text label
ID_LAYER_FILL = 311
ID_LAYER_COLOR1 = 312        # HStack wrapper (show/hide)
ID_LAYER_COLOR1_PICKER = 3120  # actual ColorPicker (set/get value)
ID_LAYER_COLOR1_LABEL = 3121  # Text label
ID_LAYER_COLOR2 = 313        # HStack wrapper (show/hide)
ID_LAYER_COLOR2_PICKER = 3130  # actual ColorPicker (set/get value)
ID_LAYER_COLOR2_LABEL = 3131  # Text label
ID_LAYER_SCALE = 314
ID_LAYER_SHIFT_X = 315
ID_LAYER_SHIFT_Y = 316
ID_LAYER_GLASS = 317
ID_LAYER_BLEND = 318
ID_LAYER_VISIBLE = 319
ID_LAYER_NAME = 320

# Group controls
ID_GROUP_NAME = 333
ID_GROUP_OPACITY = 334
ID_GROUP_BLEND = 335
ID_GROUP_BLUR = 336
ID_GROUP_LIGHTING = 337
ID_GROUP_SPECULAR = 338
ID_GROUP_VISIBLE = 339
ID_GROUP_SCALE = 340
ID_GROUP_SHIFT_X = 341
ID_GROUP_SHIFT_Y = 342
ID_GROUP_TRANSLUCENCY = 330     # the amount
ID_GROUP_TRANSLUCENCY_ON = 343
ID_GROUP_SHADOW = 331
ID_GROUP_SHADOW_OPACITY = 332

# The looks the preview can be drawn in: Icon Composer's design generations, by the
# value its ictool takes for --design-generation. They are also the picker's tags.
# "linux" is ICEdit's own: a flat SVG composed by icedit, which needs no Icon Composer.
LINUX_LOOK = "linux"
MAX_LINUX_NOTES = 4
LOOKS = (LINUX_LOOK,) if ON_LINUX else ("26", "27", LINUX_LOOK)
DEFAULT_LOOK = LINUX_LOOK if ON_LINUX else "27"

# Pane container IDs
ID_BG_PANE = 500
ID_LAYER_PANE = 501
ID_GROUP_PANE = 502
ID_LINUX_PANE = 503         # the background's settings in the Linux look

# Settings that belong to Apple's rendering and change nothing in the Linux look.
APPLE_ONLY_CONTROLS = (
    ID_LAYER_BLEND,
    ID_GROUP_BLEND, ID_GROUP_BLUR, ID_GROUP_LIGHTING, ID_GROUP_SPECULAR,
    ID_GROUP_SHADOW, ID_GROUP_SHADOW_OPACITY,
)

# The views the window does not have here: on Linux, those "type:apple" in ICEdit.json.
ABSENT_VIEWS = frozenset(APPLE_ONLY_CONTROLS + (
    ID_LOOK, ID_PREVIEW_NOTICE, ID_BTN_COMPOSER, ID_BG_PANE, ID_BG_FILL,
    ID_BG_COLOR1, ID_BG_COLOR1_PICKER, ID_BG_COLOR1_LABEL,
    ID_BG_COLOR2, ID_BG_COLOR2_PICKER, ID_BG_COLOR2_LABEL,
)) if ON_LINUX else frozenset()

DEBUG = False

LOG = f"{SCRATCH_DIR}/icedit_debug.log"
def log(msg):
    if DEBUG:
        with open(LOG, "a") as f:
            f.write(msg + "\n")


def print_env():
    """Print all environment variables to stdout, sorted by name."""
    for key, value in sorted(os.environ.items()):
        print(f"{key}={value}")


def set_value(view_id, value, target=None):
    """Set a view's value via omc_dialog_control."""
    if view_id in ABSENT_VIEWS:
        return
    t = target or WINDOW_UUID
    r = subprocess.run([DIALOG_TOOL, t, str(view_id), str(value)],
                       capture_output=True, text=True)
    if r.returncode != 0:
        log(f"set_value({view_id}) FAILED rc={r.returncode} err={r.stderr.strip()}")


def set_property(view_id, prop, value, target=None):
    """Set a view property via omc_dialog_control."""
    t = target or WINDOW_UUID
    subprocess.run([DIALOG_TOOL, t, str(view_id), "omc_set_property", prop, str(value)],
                   capture_output=True)


def enable_view(view_id, enabled=True, target=None):
    """Enable or disable a view."""
    if view_id in ABSENT_VIEWS:
        return
    t = target or WINDOW_UUID
    cmd = "omc_enable" if enabled else "omc_disable"
    subprocess.run([DIALOG_TOOL, t, str(view_id), cmd],
                   capture_output=True)


def show_view(view_id, visible=True, target=None):
    """Show or hide a view."""
    if view_id in ABSENT_VIEWS:
        return
    t = target or WINDOW_UUID
    cmd = "omc_show" if visible else "omc_hide"
    subprocess.run([DIALOG_TOOL, t, str(view_id), cmd],
                   capture_output=True)


def show_bg_pane():
    """Show the background settings of the window's look, hide others."""
    linux = get_look() == LINUX_LOOK
    if linux:
        # Filled first: a click on a pane still showing old values would apply them.
        from lib_linuxlook import populate_linux_pane
        populate_linux_pane(get_icon_path())
    show_view(ID_BG_PANE, not linux)
    show_view(ID_LINUX_PANE, linux)
    show_view(ID_LAYER_PANE, False)
    show_view(ID_GROUP_PANE, False)


def show_layer_pane():
    """Show layer settings, hide others."""
    show_view(ID_BG_PANE, False)
    show_view(ID_LINUX_PANE, False)
    show_view(ID_LAYER_PANE, True)
    show_view(ID_GROUP_PANE, False)


def show_group_pane():
    """Show group settings, hide others."""
    show_view(ID_BG_PANE, False)
    show_view(ID_LINUX_PANE, False)
    show_view(ID_LAYER_PANE, False)
    show_view(ID_GROUP_PANE, True)


def hide_panes():
    """Show no settings: nothing is selected."""
    for pane in (ID_BG_PANE, ID_LINUX_PANE, ID_LAYER_PANE, ID_GROUP_PANE):
        show_view(pane, False)


def set_state(view_id, key, value, target=None):
    """Set an ActionUI view state via omc_set_state."""
    t = target or WINDOW_UUID
    cmd = [DIALOG_TOOL, t, str(view_id), "omc_set_state", key, value]
    log(f"set_state: {' '.join(cmd)}")
    r = subprocess.run(cmd, capture_output=True, text=True)
    log(f"set_state result: rc={r.returncode} out={r.stdout.strip()} err={r.stderr.strip()}")


def set_table_rows(view_id, rows, target=None):
    """Set ActionUI Table rows via omc_table_set_rows_from_stdin.
    Each row is a list of column values, joined by tabs.
    Uses omc_table_set_rows (replaces content) to preserve selection."""
    t = target or WINDOW_UUID
    data = "\n".join("\t".join(str(c) for c in row) for row in rows)
    log(f"set_table_rows({view_id}): {len(rows)} rows")
    r = subprocess.run([DIALOG_TOOL, t, str(view_id), "omc_table_set_rows_from_stdin"],
                       input=data.encode(), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    log(f"set_table_rows result: rc={r.returncode}")


def pb_get(key):
    """Get a pasteboard value."""
    result = subprocess.run([PASTEBOARD_TOOL, key, "get"],
                           capture_output=True, text=True)
    return result.stdout.strip()


def pb_set(key, value):
    """Set a pasteboard value."""
    subprocess.run([PASTEBOARD_TOOL, key, "set", value],
                   capture_output=True)


def get_env_value(view_id):
    """Get a view's current value from environment."""
    return os.environ.get(f"OMC_ACTIONUI_VIEW_{view_id}_VALUE", "")


def get_table_value(view_id, column=1):
    """Get a table/list selected row column value from environment."""
    return os.environ.get(f"OMC_ACTIONUI_TABLE_{view_id}_COLUMN_{column}_VALUE", "")


def set_window_title(title):
    """Set the window title dynamically."""
    set_value("omc_window", title)


def set_status(msg, target=None):
    """Set the status label text.

    target names the window to write to, for a handler running in a child sheet
    whose own WINDOW_UUID is the picker's. The document's status label is id 399
    and a picker has no such view, so an untargeted write from a picker lands
    nowhere at all."""
    set_value(ID_STATUS, msg, target=target)


def load_icon_json(icon_path):
    """Load and parse an icon's icon.json file.

    Returns None when the file is missing, unreadable, or does not parse. A
    hand-edited icon, a truncated copy or one written by a newer Icon Composer
    all reach the last case, and every caller already tests for None - before
    this caught ValueError the JSONDecodeError escaped and took the whole
    handler down, so ICEdit.main's own "Failed to load icon.json" message was
    unreachable."""
    json_path = os.path.join(icon_path, "icon.json")
    if not os.path.isfile(json_path):
        return None
    try:
        with open(json_path) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def get_icon_path():
    """Get the current icon path from pasteboard."""
    return pb_get(PB_ICON_PATH)


def get_selected_layer():
    """Get the currently selected layer name from pasteboard."""
    return pb_get(PB_SELECTED_LAYER)


def get_selected_type():
    """Get the type of the currently selected row from pasteboard."""
    return pb_get(PB_SELECTED_TYPE)


def get_look():
    """Get the look the preview is drawn in."""
    look = pb_get(PB_LOOK)
    return look if look in LOOKS else DEFAULT_LOOK


def set_look(look):
    """Remember the look for this document window. Not saved in the icon."""
    pb_set(PB_LOOK, look)


def apply_look_to_controls():
    """Enable the controls that have an effect in the window's look."""
    apple = get_look() != LINUX_LOOK
    for view_id in APPLE_ONLY_CONTROLS:
        enable_view(view_id, apple)
    # Icon Composer deletes an icon's Linux settings when it saves.
    enable_view(ID_BTN_COMPOSER, apple)


def group_translucency(group):
    """(on, amount) of a group's translucency: how far it fades toward its bottom.
    A group without the key fades by 0.3 in every look, and icedit draws one it cannot read the same."""
    translucency = group.get("translucency")
    if not isinstance(translucency, dict):
        return True, 0.3
    enabled, amount = translucency.get("enabled"), translucency.get("value")
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        amount = None
    if enabled is False:
        return False, 0.5 if amount is None else max(0.0, min(1.0, float(amount)))
    if enabled is not True or amount is None:
        return True, 0.3
    return True, max(0.0, min(1.0, float(amount)))


def is_group_selected():
    """Check if the currently selected row is a group."""
    return get_selected_type() == TYPE_GROUP


def is_bg_selected():
    """Check if the currently selected row is the background."""
    return get_selected_type() == TYPE_BG


# SF Symbol names for table type/visibility columns
TYPE_LAYER = "top-layer-small.png"
TYPE_GROUP = "folder"
TYPE_BG = "layer-small.png"
VIS_ON = "eye"
VIS_OFF = "eye.slash"


def get_layer_rows(icon_data):
    """Build table rows for the layer hierarchy.
    Returns list of [indent, type_symbol, name, visibility_symbol] rows.
    Layers get an indent column; groups and background do not."""
    rows = []
    if icon_data and "groups" in icon_data:
        for group in icon_data["groups"]:
            for layer in group.get("layers", []):
                name = layer.get("name", "unnamed")
                hidden = layer.get("hidden", False)
                rows.append(["", TYPE_LAYER, name, VIS_OFF if hidden else VIS_ON])
            group_name = group.get("name", "") or "Group"
            g_hidden = False
            for spec in group.get("hidden-specializations", []):
                if spec.get("idiom") == "square":
                    g_hidden = spec.get("value", False)
                    break
            rows.append([TYPE_GROUP, "", group_name, VIS_OFF if g_hidden else VIS_ON])
    rows.append([TYPE_BG, "", "Background", ""])
    return rows


def get_layers(icon_data):
    """Extract layer/group names from icon data (for compatibility).
    Returns flat list of names from column 3 of get_layer_rows."""
    return [row[2] for row in get_layer_rows(icon_data)]

def group_index_from_list(icon_data, list_item_name):
    """Get the 1-based group index for a group list item."""
    if not icon_data or "groups" not in icon_data:
        return 1

    for i, group in enumerate(icon_data["groups"]):
        shown = group.get("name", "") or "Group"
        if shown == list_item_name:
            return i + 1
    return 1


def find_layer(icon_data, layer_name):
    """Find a layer dict by name. Returns (group_index, layer_index, layer_dict) or None."""
    if not icon_data or "groups" not in icon_data:
        return None
    for gi, group in enumerate(icon_data["groups"]):
        for li, layer in enumerate(group.get("layers", [])):
            if layer.get("name") == layer_name:
                return (gi, li, layer)
    return None


def get_group(icon_data, group_index=1):
    """Get a group dict by 1-based index."""
    if not icon_data or "groups" not in icon_data:
        return None
    groups = icon_data["groups"]
    idx = group_index - 1
    if 0 <= idx < len(groups):
        return groups[idx]
    return None



def run_icedit(*args):
    """Run the icedit CLI tool and return the result."""
    cmd = [ICEDIT_TOOL] + [str(a) for a in args]
    log(f"run_icedit: {' '.join(cmd)}")
    r = subprocess.run(cmd, capture_output=True, text=True)
    log(f"run_icedit result: rc={r.returncode} out={r.stdout.strip()} err={r.stderr.strip()}")
    return r


def populate_layer_list(icon_data, target=None):
    """Populate the layer table from icon data."""
    rows = get_layer_rows(icon_data)
    set_table_rows(ID_LAYER_LIST, rows, target=target)


def recheck_preview(icon_path, target_uuid=None):
    """Re-render if the preview was blocked and Icon Composer has since arrived.

    Every handler is a fresh process that resolves ICTOOL at import, so any
    ACTION taken after installing Icon Composer already picks it up. Window
    activation is the one path that does not: it returns early unless the file
    changed on disk, so a user who installs the tool and comes back to a window
    they are not editing would sit in front of a notice that is no longer true.

    Costs nothing in the normal case - the flag is unset, so this returns before
    doing any work, and a full render is only spent on the transition."""
    if pb_get(PB_PREVIEW_BLOCKED) != "1":
        return None
    if not ICTOOL or not os.path.isfile(ICTOOL):
        return None
    if not icon_path or not os.path.isdir(icon_path):
        return None
    return render_preview(icon_path, target_uuid=target_uuid)


BLANK_PREVIEW = os.path.join(APP_BUNDLE, "Contents/Resources/Blank.png")


def preview_path(uuid, slot, extension):
    return f"{SCRATCH_DIR}/icedit_preview_{uuid}_{slot}.{extension}"


def next_preview_slot(uuid):
    """The slot to draw the next preview in. Two file names alternate, so ActionUI's
    Image sees a different path each time."""
    return 1 - int(pb_get(f"icedit_preview_slot_{uuid}") or "0")


def finish_preview_slot(uuid, slot):
    """The preview in this slot is on screen: remember it and delete the other slot's."""
    pb_set(f"icedit_preview_slot_{uuid}", str(slot))
    for extension in ("png", "svg"):
        try:
            os.remove(preview_path(uuid, 1 - slot, extension))
        except OSError:
            pass


def render_linux_preview(icon_path, target_uuid=None):
    """Compose the icon as the flat SVG a Linux desktop shows, and preview that file:
    what is on screen is what is exported."""
    show_view(ID_PREVIEW_NOTICE, False, target=target_uuid)
    pb_set(PB_PREVIEW_BLOCKED, "")

    uuid = target_uuid or WINDOW_UUID
    new_slot = next_preview_slot(uuid)
    svg_path = preview_path(uuid, new_slot, "svg")
    result = run_icedit("compose_linux", icon_path, "--output", svg_path)
    if result.returncode != 0 or not os.path.isfile(svg_path):
        set_status(command_error(result, "The Linux icon could not be composed"),
                   target=target_uuid)
        return None
    if get_look() != LINUX_LOOK:
        # Another look was chosen while this was drawn; see render_preview.
        return None

    set_value(ID_PREVIEW, svg_path, target=target_uuid)
    finish_preview_slot(uuid, new_slot)

    # A view of its own rather than the status line, which the next message replaces:
    # these stay true for as long as the icon is as it is.
    notes = [line[len("Warning: "):] for line in result.stderr.splitlines()
             if line.startswith("Warning: ")]
    if notes:
        shown = notes[:MAX_LINUX_NOTES]
        if len(notes) > len(shown):
            shown.append(f"... and {len(notes) - len(shown)} more")
        set_value(ID_LINUX_NOTE, "\n".join(shown), target=target_uuid)
    show_view(ID_LINUX_NOTE, bool(notes), target=target_uuid)
    return svg_path


def command_error(result, fallback):
    """The last line an icedit command said about its failure, without "Error: "."""
    lines = [line for line in (result.stderr or result.stdout or "").splitlines() if line.strip()]
    if not lines:
        return fallback
    last = lines[-1].strip()
    return last[len("Error: "):] if last.startswith("Error: ") else last


def run_ictool(icon_path, png_path, platform, look):
    """Render the icon with ictool in one look. Returns (completed process, whether
    the look was used).

    An ictool from before macOS 27 does not know --design-generation and has one
    look only. It is asked again without the option, so the preview still shows
    something; when that fails too, the first error is the one worth reporting."""
    command = [
        ICTOOL, icon_path,
        "--export-image",
        "--output-file", png_path,
        "--platform", platform,
        "--rendition", "Default",
        "--width", "1024",
        "--height", "1024",
        "--scale", "1"
    ]
    result = subprocess.run(command + ["--design-generation", look],
                            capture_output=True, text=True)
    if result.returncode == 0:
        return result, True
    plain = subprocess.run(command, capture_output=True, text=True)
    if plain.returncode == 0:
        return plain, False
    return result, False


def render_preview(icon_path, platform="macOS", target_uuid=None):
    """Render the icon in the window's look and update the preview image."""
    # Read once: a second read could see another handler's look and ask ictool for "linux".
    look = get_look()
    if look == LINUX_LOOK:
        return render_linux_preview(icon_path, target_uuid=target_uuid)
    show_view(ID_LINUX_NOTE, False, target=target_uuid)

    # `not ICTOOL` first, and not merely for brevity: find_icon_composer returns
    # None when nothing was found, and os.path.isfile(None) raises TypeError
    # rather than answering False - it catches OSError and ValueError, not that.
    # So on a machine without Icon Composer this line used to take down every
    # one of render_preview's callers before the message below could run.
    if not ICTOOL or not os.path.isfile(ICTOOL):
        # A notice that stays put, because the condition does. The status line
        # is overwritten by the next handler that says anything, which would
        # leave a permanently blank preview with nothing explaining it.
        show_view(ID_PREVIEW_NOTICE, True, target=target_uuid)
        # The notice does not cover the image: without this the Linux look's picture
        # stayed under it, labeled 26 or 27.
        set_value(ID_PREVIEW, BLANK_PREVIEW, target=target_uuid)
        pb_set(PB_PREVIEW_BLOCKED, "1")
        set_status("Icon Composer not installed - preview unavailable",
                   target=target_uuid)
        return None

    # Present: take the notice down. Anything that fails past this point is a
    # render failure rather than a missing tool, and says so on the status line.
    show_view(ID_PREVIEW_NOTICE, False, target=target_uuid)
    pb_set(PB_PREVIEW_BLOCKED, "")

    uuid = target_uuid or WINDOW_UUID
    new_slot = next_preview_slot(uuid)
    png_path = preview_path(uuid, new_slot, "png")

    result, look_used = run_ictool(icon_path, png_path, platform, look)

    if result.returncode != 0:
        err = (result.stderr.strip() or result.stdout.strip())
        log(f"ictool failed: {err}")
        set_status(f"ictool: {err}", target=target_uuid)
        return None

    if os.path.isfile(png_path):
        if get_look() != look:
            # Another look was chosen while ictool drew. The handler that chose it
            # draws that one, and this picture, often landing after it, would
            # replace it with the old look. The file is left for the next render.
            return None
        set_value(ID_PREVIEW, png_path, target=target_uuid)
        if not look_used:
            set_status(f"This Icon Composer cannot draw the {look} look - showing its own",
                       target=target_uuid)
        finish_preview_slot(uuid, new_slot)
        return png_path

    set_status("No PNG generated", target=target_uuid)
    return None


def color_to_hex(color_str):
    """Convert Icon Composer color string to '#RRGGBB' or '#RRGGBBAA'.
    Supports extended-srgb:, srgb:, display-p3:, extended-gray: prefixes."""
    if not color_str:
        return ""
    # All RGB color formats use 'prefix:R,G,B,A' with floats 0-1.
    # round(), not int(): truncating discards the fraction, and the icon format
    # writes five decimal places, so a channel that is not an exact multiple of
    # 1/255 came back one step low. 0.53333 * 255 is 135.99, which int() turned
    # into 135, so the #0088FF the applet itself wrote read back as #0087FF.
    for prefix in ("extended-srgb:", "srgb:", "display-p3:"):
        if color_str.startswith(prefix):
            parts = color_str[len(prefix):].split(",")
            if len(parts) >= 3:
                r = max(0, min(255, round(float(parts[0]) * 255)))
                g = max(0, min(255, round(float(parts[1]) * 255)))
                b = max(0, min(255, round(float(parts[2]) * 255)))
                a = float(parts[3]) if len(parts) > 3 else 1.0
                if a >= 1.0:
                    return f"#{r:02X}{g:02X}{b:02X}"
                else:
                    ai = max(0, min(255, round(a * 255)))
                    return f"#{r:02X}{g:02X}{b:02X}{ai:02X}"
    if color_str.startswith("extended-gray:"):
        parts = color_str[len("extended-gray:"):].split(",")
        if len(parts) >= 1:
            v = max(0, min(255, round(float(parts[0]) * 255)))
            return f"#{v:02X}{v:02X}{v:02X}"
    # Already hex or named color — pass through
    return color_str



def parse_fill(fill_value):
    """Parse a fill value into (fill_type, color1, color2).
    Returns ('none'|'automatic'|'solid'|'auto-gradient'|'gradient', color_str, color_str_or_None).
    Missing/absent fill returns 'none'."""
    if fill_value is None:
        return ("none", "", None)
    if fill_value == "none":
        return ("none", "", None)
    if fill_value == "automatic":
        return ("automatic", "", None)
    if not isinstance(fill_value, dict):
        return ("none", "", None)
    if "solid" in fill_value:
        return ("solid", fill_value["solid"], None)
    if "automatic-gradient" in fill_value:
        return ("auto-gradient", fill_value["automatic-gradient"], None)
    if "linear-gradient" in fill_value:
        colors = fill_value["linear-gradient"]
        if isinstance(colors, list):
            c1 = colors[0] if len(colors) > 0 else ""
            c2 = colors[1] if len(colors) > 1 else ""
            return ("gradient", c1, c2)
    return ("none", "", None)


def automatic_colors(color):
    """The start and stop colors, as hex, that an automatic gradient of a hex color is drawn in."""
    helper = os.path.join(APP_BUNDLE, "Contents/Helpers/icedit")
    if helper not in sys.path:
        sys.path.append(helper)
    from icon_editor import flat_color, flat_svg
    base = flat_color.parse_svg_color(color.lower())
    if base is None:
        return color, color
    # A see-through color is seen through at both ends.
    alpha = color[7:].upper() if len(color) == 9 else ""
    return tuple(flat_color.hex_text(end).upper() + alpha for end in flat_svg.automatic_colors(base))


def colors_for_kind(kind_picker, kind, old_kind, color1, color2):
    """The two colors a fill starts with when kind_picker changes its kind, from those in the wells.

    A gradient starts as the automatic gradient of the color so far, not as two equal colors.
    One still in those colors goes back to the color it came from, so that changing the kind
    back and forth changes nothing. A color just picked in a well stays as it is."""
    if os.environ.get("OMC_ACTIONUI_TRIGGER_VIEW_ID", "").strip() not in ("", str(kind_picker)):
        return color1, color2
    if kind == "gradient" and old_kind != "gradient" and color1:
        return automatic_colors(color1)
    if kind in ("solid", "auto-gradient") and old_kind == "gradient" and color2:
        for color in (color1, color2):
            if automatic_colors(color) == (color1.upper(), color2.upper()):
                return color, color2
    return color1, color2


def populate_bg_pane(icon_data):
    """Fill the background pane from the icon."""
    bg_type, bg_c1, bg_c2 = parse_fill((icon_data or {}).get("fill"))
    set_value(ID_BG_FILL, bg_type)
    set_value(ID_BG_COLOR1_PICKER, color_to_hex(bg_c1))
    set_value(ID_BG_COLOR2_PICKER, color_to_hex(bg_c2) if bg_c2 else "")
    show_view(ID_BG_COLOR1, bg_type in ("solid", "auto-gradient", "gradient"))
    show_view(ID_BG_COLOR2, bg_type == "gradient")
    set_value(ID_BG_COLOR1_LABEL, "Start" if bg_type == "gradient" else "Color")
    set_value(ID_BG_COLOR2_LABEL, "Stop")


ALERT_TOOL = os.path.join(SUPPORT_PATH, "alert")


def file_hash(path):
    """Compute SHA-256 hash of a file. Returns hex string or empty on error."""
    import hashlib
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                h.update(chunk)
        return h.hexdigest()
    except (OSError, IOError):
        return ""


LINUX_SETTINGS_FILE = "linux.json"


def has_linux_settings(icon_path):
    """True if the icon carries settings of its own for the Linux look."""
    return bool(icon_path) and os.path.lexists(os.path.join(icon_path, LINUX_SETTINGS_FILE))


def would_lose_linux_settings(icon_path):
    """True if deleting the icon's linux.json, as Icon Composer does, would change its
    Linux look. A file left with nothing but its version holds no setting."""
    if not has_linux_settings(icon_path):
        return False
    try:
        with open(os.path.join(icon_path, LINUX_SETTINGS_FILE), encoding="utf-8") as f:
            settings = json.load(f)
    except (OSError, ValueError):
        return True
    return not isinstance(settings, dict) or bool(set(settings) - {"version"})


def document_hash(icon_path):
    """Fingerprint an icon's settings: icon.json, and linux.json when it has one.
    Empty when icon.json cannot be read."""
    icon_hash = file_hash(os.path.join(icon_path, "icon.json"))
    if not icon_hash or not has_linux_settings(icon_path):
        return icon_hash
    return icon_hash + ":" + file_hash(os.path.join(icon_path, LINUX_SETTINGS_FILE))


def store_original_hash():
    """Compute and store the fingerprint of the original icon on disk."""
    original = get_original_icon_path()
    if original:
        pb_set(PB_ORIGINAL_HASH, document_hash(original))
    else:
        pb_set(PB_ORIGINAL_HASH, "")


def is_dirty():
    """Return True if the working copy has unsaved changes."""
    return pb_get(PB_DIRTY) == "1"


def mark_dirty():
    """Mark the working copy as having unsaved changes."""
    pb_set(PB_DIRTY, "1")


def mark_clean():
    """Mark the working copy as saved (no unsaved changes)."""
    pb_set(PB_DIRTY, "")


def get_original_icon_path():
    """Get the original icon path (empty string for new unsaved icons)."""
    return pb_get(PB_ORIGINAL_ICON_PATH)


def create_working_copy(original_path):
    """Copy original .icon bundle to a temp working directory.
    Returns the path to the working copy."""
    import shutil
    work_dir = f"{SCRATCH_DIR}/icedit_work_{WINDOW_UUID}"
    work_icon = os.path.join(work_dir, os.path.basename(original_path))
    if os.path.exists(work_dir):
        shutil.rmtree(work_dir)
    os.makedirs(work_dir)
    shutil.copytree(original_path, work_icon)
    return work_icon


def create_new_icon():
    """Create a new empty .icon bundle with default background fill.
    Uses icedit tool's create command. Returns the path to the working copy."""
    import shutil
    work_dir = f"{SCRATCH_DIR}/icedit_work_{WINDOW_UUID}"
    work_icon = os.path.join(work_dir, "Untitled.icon")
    if os.path.exists(work_dir):
        shutil.rmtree(work_dir)
    os.makedirs(work_dir)
    run_icedit("create", work_icon, "#0088FF")
    return work_icon


def save_icon_to(dest_path):
    """Copy the working icon to a destination path.
    Creates .icon extension if not present. Returns the final path, or None if
    nothing was written - in which case whatever was already at dest_path is
    exactly as it was.

    The destination is never removed before the replacement exists. The old code
    did exactly that, guarded only by a check that the working-copy PATH was a
    non-empty string rather than that it still existed, and $TMPDIR is swept on
    reboot and by tmp cleaners while the pasteboard entry naming the working
    copy outlives the files. So a window left open across a sweep was a live
    document whose working copy was gone, and Save deleted the user's .icon
    bundle and then raised on the copytree meant to replace it.

    The new bundle is built in a fresh temporary directory beside the
    destination, the existing document is moved into another one, and the new
    bundle is renamed into place. Both renames are between siblings, so both are
    within one filesystem and neither can half-finish. Anything that fails rolls
    back and returns None.

    Every temporary name comes from tempfile.mkdtemp rather than being a fixed
    sibling of dest_path, and that is the important part rather than a detail.
    A fixed name has to be cleared before it can be reused, and the one thing
    that must never be cleared is the directory the previous document was moved
    into: if the process dies between the two renames - force quit, power loss -
    that directory IS the user's document, and a later Save that swept the name
    clean would delete the only copy. Unique names are never reused, so nothing
    ever has to be swept, and a crash leaves the document under a name that says
    what it is instead of under one the next Save will destroy.

    Clearing them is also always a rmtree of a directory this function created,
    never of whatever happens to sit at a guessed path. rmtree raises on a file
    or a symlink and ignore_errors swallows that, so a leftover of the wrong
    type at a fixed name could never be removed and would block every later
    Save to that path.

    A destination that is a file or a symlink is replaced by the bundle rather
    than refused. The old code raised on both. Replacing is what choosing an
    existing name in a save dialog means; note that for a symlink it is the LINK
    that is replaced, and whatever it pointed at is left alone.

    The isdir check below is belt and braces: copytree scans its source before
    it creates anything, so a missing working copy already fails before the
    destination is touched. It stays because it states the precondition out loud
    and logs which one failed."""
    import shutil
    import tempfile
    if not dest_path.endswith(".icon"):
        dest_path += ".icon"
    work_icon = get_icon_path()
    if not work_icon or not os.path.isdir(work_icon):
        log(f"save_icon_to: working copy is gone: '{work_icon}'")
        return None

    parent = os.path.dirname(dest_path) or "."
    base = os.path.basename(dest_path)

    try:
        staging_dir = tempfile.mkdtemp(prefix=f"{base}.icedit-new-", dir=parent)
    except OSError as err:
        log(f"save_icon_to: could not stage beside '{dest_path}': {err}")
        return None

    staging = os.path.join(staging_dir, base)
    try:
        shutil.copytree(work_icon, staging)
    except (OSError, shutil.Error) as err:
        log(f"save_icon_to: staging copy failed: {err}")
        shutil.rmtree(staging_dir, ignore_errors=True)
        return None

    # lexists, not exists: a dangling symlink is still something in the way.
    retired_dir = None
    retired = None
    try:
        if os.path.lexists(dest_path):
            retired_dir = tempfile.mkdtemp(prefix=f"{base}.icedit-old-", dir=parent)
            retired = os.path.join(retired_dir, base)
            os.rename(dest_path, retired)
        os.rename(staging, dest_path)
    except OSError as err:
        log(f"save_icon_to: swap failed: {err}")
        # Guarded on retired actually being there, not just on the rename
        # having been attempted: if it was the FIRST rename that failed - the
        # destination removed by something else between the probe above and the
        # call - then nothing was moved, and renaming it back would raise from
        # inside this handler and escape as an exception rather than as None.
        # That race cannot be provoked from a test, so this line is reasoned
        # rather than covered.
        if retired is not None and os.path.lexists(retired) and not os.path.lexists(dest_path):
            try:
                os.rename(retired, dest_path)
            except OSError as rollback_err:
                # The document is still whole, just under the temporary name,
                # which is why that name says what it holds.
                log(f"save_icon_to: rollback failed, document is at '{retired}': {rollback_err}")
        shutil.rmtree(staging_dir, ignore_errors=True)
        if retired_dir is not None and not os.path.lexists(retired):
            shutil.rmtree(retired_dir, ignore_errors=True)
        return None

    shutil.rmtree(staging_dir, ignore_errors=True)
    if retired_dir is not None:
        shutil.rmtree(retired_dir, ignore_errors=True)
    return dest_path


def save_destination(chosen_path):
    """Where to save for a path chosen in the Save As panel, and whether an icon is
    already there that the panel did not ask about.

    Where a .icon is a plain folder, as on Linux, the panel goes into it instead of
    offering to replace it, and the chosen path is inside that icon. The icon itself is
    what is meant: a document saved inside another would be lost at the outer one's next
    save. And save_icon_to adds a missing extension, so the panel asked about another name."""
    folder = os.path.dirname(chosen_path)
    while folder not in ("", "/"):
        if folder.endswith(".icon") and os.path.isfile(os.path.join(folder, "icon.json")):
            return folder, True
        folder = os.path.dirname(folder)
    if chosen_path.endswith(".icon"):
        return chosen_path, False
    named = chosen_path + ".icon"
    return named, os.path.lexists(named)


def cleanup_state():
    """Clean up all pasteboard, temp files, and state for this window."""
    import shutil
    import glob as _glob
    work_dir = f"{SCRATCH_DIR}/icedit_work_{WINDOW_UUID}"
    if os.path.exists(work_dir):
        shutil.rmtree(work_dir)
    # Remove this window's previews
    for f in _glob.glob(f"{SCRATCH_DIR}/icedit_preview_{WINDOW_UUID}_*"):
        try:
            os.remove(f)
        except OSError:
            pass
    # Remove the symbol pickers' rendered SVGs for this window. The Symbol Fonts
    # picker keeps two - the preview handler's and the add handler's, which
    # renders its own rather than trusting the preview's.
    for svg in (f"{SCRATCH_DIR}/icedit_sfsymbol_{WINDOW_UUID}.svg",
                f"{SCRATCH_DIR}/icedit_matsymbol_{WINDOW_UUID}.svg",
                f"{SCRATCH_DIR}/icedit_symbolfont_preview_{WINDOW_UUID}.svg",
                f"{SCRATCH_DIR}/icedit_symbolfont_add_{WINDOW_UUID}.svg"):
        if os.path.isfile(svg):
            try:
                os.remove(svg)
            except OSError:
                pass
    pb_set(PB_ICON_PATH, "")
    pb_set(PB_ORIGINAL_ICON_PATH, "")
    pb_set(PB_SELECTED_LAYER, "")
    pb_set(PB_SELECTED_TYPE, "")
    pb_set(PB_DIRTY, "")
    pb_set(PB_ORIGINAL_HASH, "")
    pb_set(PB_LOOK, "")
    pb_set(f"icedit_preview_slot_{WINDOW_UUID}", "")
    pb_set(PB_CLOSE_AFTER_SAVE, "")
