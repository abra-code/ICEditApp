#!/usr/bin/env python3
"""Puts the helpers ICEdit needs on Linux into a copy of ICEdit.app.

    update_linux_helpers.py <ICEdit.app> [--glyphsvg-repo <folder>]

What goes in (none of it is in this repository, see .gitignore):
  Contents/Helpers/glyphsvg/glyphsvg.py   the Python version of glyphsvg
  Contents/Helpers/glyphsvg/material/     Google's Material Symbols
  Contents/Helpers/glyphsvg/sets/         the fonts of the Symbol Fonts picker
  Contents/Library/Packages/fontTools/    the package glyphsvg.py reads fonts with, from PyPI,
                                          checked against the SHA-256 below
What goes out: the Mac's glyphsvg program and the SF Symbols names, which Linux has no use for.

The fonts come from the glyphsvg checkout (beside this repository unless told otherwise). Fonts it
lacks are downloaded there first by its own scripts. Everything is gathered and tried in a temporary
folder before the app is changed. AppletBuilder adds the engine and Python afterward:

    appletbuilder build <ICEdit.app>

Runs on Linux and macOS, with Python 3.11 or newer. It refuses an app that has a Mac engine: that is
the Mac build, whose helpers update_icedit.sh makes.
"""

import argparse
import hashlib
import http.client
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

FONTTOOLS_VERSION = "4.69.1"
FONTTOOLS_URL = ("https://files.pythonhosted.org/packages/43/ef/3575cacafe63d7d78b639e815bb3637cd0a66c6365efc5aed636a92cdb12/"
                 f"fonttools-{FONTTOOLS_VERSION}-py3-none-any.whl")
FONTTOOLS_SHA256 = "20e9dfac71694d9eeae48bb53c877bdf43b914794d69a769940728a1929cc835"

MATERIAL_METADATA = "material_symbols_metadata.json"


class PayloadError(Exception):
    """The helpers cannot be made. The message says why."""


def material_files(app):
    """The Material Symbols files of the style the picker shows."""
    path = os.path.join(app, "Contents/Resources/Scripts/lib_material.py")
    with open(path, encoding="utf-8") as f:
        found = re.search(r'^STYLE = "([A-Za-z]+)"', f.read(), re.MULTILINE)
    if found is None:
        raise PayloadError(f"cannot read STYLE from {path}")
    return [f"MaterialSymbols{found[1]}.ttf", f"MaterialSymbols{found[1]}.codepoints", MATERIAL_METADATA]


def set_files(folder):
    """The files of a glyph set: its manifest, those the manifest names, and its license."""
    names = ["glyphset.conf"] + sorted(n for n in os.listdir(folder) if n.startswith("LICENSE"))
    with open(os.path.join(folder, "glyphset.conf"), encoding="utf-8") as f:
        for line in f:
            # As glyphsvg reads it: "#" starts a comment anywhere, and keys are matched case-blind.
            key, equals, value = line.partition("#")[0].partition("=")
            key = key.strip().lower()
            if not equals or not value.strip():
                continue
            if key in ("font", "codepoints", "metadata"):
                names.append(value.strip())
            elif key == "face":
                names += value.split()[1:]  # the face's name, then its files
    for name in names:
        if os.path.basename(name) != name:
            raise PayloadError(f"{folder}/glyphset.conf names a file outside its folder: {name}")
    return list(dict.fromkeys(names))


def missing(folder, names):
    return [n for n in names if not os.path.isfile(os.path.join(folder, n)) or not os.path.getsize(os.path.join(folder, n))]


def gather(source, names, download, destination):
    """Copies names from source to destination, after running download when source lacks some."""
    if missing(source, names):
        print(f"  downloading into {source}")
        if subprocess.run(download, cwd=source).returncode != 0:
            raise PayloadError(f"{' '.join(download)} failed in {source}")
    still = missing(source, names)
    if still:
        raise PayloadError(f"{source} has no {', '.join(still)}")
    os.makedirs(destination)
    for name in names:
        shutil.copyfile(os.path.join(source, name), os.path.join(destination, name))


def fetch_fonttools(work, destination):
    wheel = os.path.join(work, "fonttools.whl")
    print(f"  downloading fontTools {FONTTOOLS_VERSION}")
    with urllib.request.urlopen(FONTTOOLS_URL, timeout=60) as response, open(wheel, "wb") as f:
        shutil.copyfileobj(response, f)
    with open(wheel, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest != FONTTOOLS_SHA256:
        raise PayloadError(f"fontTools has SHA-256 {digest}, not the pinned {FONTTOOLS_SHA256}")
    # Only the package and its license: the wheel's commands and manual page are not used.
    with zipfile.ZipFile(wheel) as archive:
        names = [n for n in archive.namelist() if n.startswith("fontTools/") or "/licenses/" in n]
        archive.extractall(destination, names)


def try_rendering(glyphsvg, packages):
    """Draws a symbol of Material Symbols and of every set, as the pickers do."""
    environment = dict(os.environ, PYTHONPATH=packages, PYTHONDONTWRITEBYTECODE="1",
                       GLYPHSVG_MATERIAL_DIR=os.path.join(glyphsvg, "material"))
    program = [sys.executable, os.path.join(glyphsvg, "glyphsvg.py")]
    sources = [("Material Symbols", os.path.join(glyphsvg, "material"), None)]
    sets = os.path.join(glyphsvg, "sets")
    sources += [(name, os.path.join(sets, name), os.path.join(sets, name)) for name in sorted(os.listdir(sets))]
    for title, folder, glyph_set in sources:
        tables = sorted(n for n in os.listdir(folder) if n.endswith(".codepoints"))
        with open(os.path.join(folder, tables[0]), encoding="utf-8") as f:
            symbol = f.readline().split(" ")[0]
        if glyph_set is None:
            style = tables[0][len("MaterialSymbols"):-len(".codepoints")].lower()
            arguments = [f"--material={style}", symbol, "256"]
        else:
            arguments = [f"--set={glyph_set}", symbol, "256"]
        output = os.path.join(os.path.dirname(glyphsvg), "probe.svg")
        result = subprocess.run(program + arguments + [f"--output={output}"], env=environment, capture_output=True, text=True)
        drawn = ""
        if os.path.isfile(output):
            with open(output, encoding="utf-8") as f:
                drawn = f.read()
            os.remove(output)
        if result.returncode != 0 or "<path" not in drawn:
            raise PayloadError(f"glyphsvg.py does not draw '{symbol}' of {title}: {result.stderr.strip()}")
        print(f"  {title}: draws '{symbol}'")


def replace_folder(new, old):
    if os.path.isdir(old):
        shutil.rmtree(old)
    os.makedirs(os.path.dirname(old), exist_ok=True)
    shutil.move(new, old)


def update(app, repo):
    if not os.path.isfile(os.path.join(app, "Contents/Resources/Scripts/lib_glyphsvg.py")):
        raise PayloadError(f"{app} is not ICEdit.app")
    if os.path.isdir(os.path.join(app, "Contents/MacOS")):
        raise PayloadError(f"{app} is a Mac build. Give a fresh checkout's ICEdit.app, or a copy without Contents/MacOS")
    program = os.path.join(repo, "python/glyphsvg.py")
    if not os.path.isfile(program):
        raise PayloadError(f"no glyphsvg checkout at {repo} (https://github.com/abra-code/glyphsvg), or one without python/glyphsvg.py")

    with tempfile.TemporaryDirectory(prefix="icedit-linux-") as work:
        glyphsvg = os.path.join(work, "glyphsvg")
        packages = os.path.join(work, "packages")
        os.makedirs(glyphsvg)
        shutil.copyfile(program, os.path.join(glyphsvg, "glyphsvg.py"))
        print("Fonts")
        gather(os.path.join(repo, "material"), material_files(app), ["/bin/bash", "download.sh"], os.path.join(glyphsvg, "material"))
        sets = os.path.join(repo, "sets")
        names = sorted(n for n in os.listdir(sets) if os.path.isfile(os.path.join(sets, n, "glyphset.conf")))
        if not names:
            raise PayloadError(f"no glyph sets in {sets}")
        for name in names:
            folder = os.path.join(sets, name)
            gather(folder, set_files(folder), [sys.executable, "download.py"], os.path.join(glyphsvg, "sets", name))
        print("fontTools")
        fetch_fonttools(work, packages)
        print("Trial")
        try_rendering(glyphsvg, packages)

        replace_folder(glyphsvg, os.path.join(app, "Contents/Helpers/glyphsvg"))
        for name in os.listdir(packages):
            replace_folder(os.path.join(packages, name), os.path.join(app, "Contents/Library/Packages", name))
    print(f"{app} has its Linux helpers. Next: appletbuilder build {app}")


def main():
    parser = argparse.ArgumentParser(description="Puts the helpers ICEdit needs on Linux into a copy of ICEdit.app.")
    parser.add_argument("app", help="the ICEdit.app to change: a fresh checkout's, or a copy")
    parser.add_argument("--glyphsvg-repo", default=os.path.join(os.path.dirname(REPO), "glyphsvg"), help="default: %(default)s")
    arguments = parser.parse_args()
    if sys.version_info < (3, 11):
        print(f"error: fontTools {FONTTOOLS_VERSION} needs Python 3.11 or newer, and this is {sys.version.split()[0]} ({sys.executable})", file=sys.stderr)
        return 1
    try:
        update(os.path.abspath(arguments.app), os.path.abspath(arguments.glyphsvg_repo))
    except (PayloadError, OSError, http.client.HTTPException, zipfile.BadZipFile) as error:
        print(f"error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
