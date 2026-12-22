#!/usr/bin/env python3
"""Open an icon on Linux: a .icon is a folder there, which only a folder chooser can pick."""

import os
import runpy

os.environ["OMC_OBJ_PATH"] = os.environ.get("OMC_DLG_CHOOSE_FOLDER_PATH", "").rstrip("/")
runpy.run_path(os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                            "Contents/Resources/Scripts/ICEdit.open.py"),
               run_name="__main__")
