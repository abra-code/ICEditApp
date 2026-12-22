#!/usr/bin/env python3
"""linux_oracle.py <icon> <key>: one setting of an icon's linux.json.

Prints compact JSON, nothing when the key is absent, NOFILE when the icon has no
linux.json. The key "direction" prints the face gradient's start and stop."""

import json
import os
import sys

path = os.path.join(sys.argv[1], "linux.json")
key = sys.argv[2]
if not os.path.exists(path):
    print("NOFILE")
    sys.exit(0)
with open(path) as f:
    settings = json.load(f)
if key == "direction":
    orientation = settings["face-fill"]["orientation"]
    print(" ".join("%g" % orientation[end][axis] for end in ("start", "stop") for axis in ("x", "y")))
elif key in settings:
    print(json.dumps(settings[key], separators=(",", ":")))
