"""The glyphsvg helper, which draws a glyph of a font as an SVG file.

On macOS it is a program. On Linux it is a Python script with the same arguments, run
with the Python that runs this handler; it reads fonts with the fontTools package in
Contents/Library/Packages."""

import os
import sys

GLYPHSVG_DIR = os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""), "Contents/Helpers/glyphsvg")

if sys.platform.startswith("linux"):
    GLYPHSVG = os.path.join(GLYPHSVG_DIR, "glyphsvg.py")
    GLYPHSVG_COMMAND = [sys.executable, GLYPHSVG]
else:
    GLYPHSVG = os.path.join(GLYPHSVG_DIR, "glyphsvg")
    GLYPHSVG_COMMAND = [GLYPHSVG]
