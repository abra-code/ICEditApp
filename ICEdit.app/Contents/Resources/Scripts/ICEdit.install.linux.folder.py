#!/usr/bin/env python3
"""Install the Linux icon, on Linux: an app is a folder there, which only a folder chooser
can pick."""

import os
import runpy

os.environ["OMC_DLG_CHOOSE_OBJECT_PATH"] = os.environ.get("OMC_DLG_CHOOSE_FOLDER_PATH", "").rstrip("/")
runpy.run_path(os.path.join(os.environ.get("OMC_APP_BUNDLE_PATH", ""),
                            "Contents/Resources/Scripts/ICEdit.install.linux.py"),
               run_name="__main__")
