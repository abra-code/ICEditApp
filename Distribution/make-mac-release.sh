#!/bin/bash
#
# make-mac-release.sh - builds the macOS apps of a ICEdit release, one per architecture, with the
# embedded Python thinned, signed with a Developer ID and ready to notarize.
#
# It makes <dist root>/<version>/<arch>/ICEdit.app for arm64 and x86_64 (only one with --arch), where
# <version> is the CFBundleVersion of ICEdit.app/Contents/Info.plist and the default dist root is
# ../../Development-Distributions/ICEditApp-Distributions, relative to this repository.
# Once, for both architectures, in a work folder:
#   1. copies ICEdit.app from this repository, without its Python
#   2. builds it with AppletBuilder: validation, and the engine and Python of this AppletBuilder
#   3. builds glyphsvg from the tag that the Linux release has too (GLYPHSVG_TAG in
#      .github/workflows/release.yml), and checks the fonts (update_icedit.sh)
#   4. thins the Python by ICEdit.thinning-plan.json, which is committed. AppletBuilder tries the
#      result and refuses a plan that removes something ICEdit imports
# Then for each architecture:
#   5. builds a copy with AppletBuilder: thinning to the architecture, and signing with the
#      Developer ID (hardened runtime, timestamp) and OMCApplet.entitlements
#   6. runs Tests/ against it, when this Mac can run that architecture (x86_64 on Apple silicon
#      needs Rosetta). The integration test (Tests/*.itest.sh) is not among them: Command Workshop
#      turns its test hooks off in an app signed for distribution. Run it on ICEdit.app here, with
#      "appletbuilder itest"
#   7. checks the signatures and that every program in it is for that architecture only
# Notarizing, stapling and zipping are left to you; the summary prints the commands.
#
# Requirements
#   - AppletBuilder.app: $APPLETBUILDER (the app or its Contents/Resources/Agents/appletbuilder),
#     else ../OMC/Distribution/AppletBuilder.app beside this repository, else
#     /Applications/AppletBuilder.app
#   - a "Developer ID Application" identity in the keychain (--identity when there is more than one)
#   - a glyphsvg checkout with that tag: $GLYPHSVG_REPO, else ../glyphsvg beside this repository
#   - the Xcode command line tools
#   - network for the timestamps, and for the fonts when ICEdit.app does not have them yet
#
# Style: no `set -e`; every command's status is checked where it runs.

SCRIPT_DIR="$(CDPATH= cd -P -- "$(/usr/bin/dirname -- "$0")" && pwd)"
REPO_ROOT="$(CDPATH= cd -P -- "$SCRIPT_DIR/.." && pwd)"
if [ -z "$SCRIPT_DIR" ] || [ -z "$REPO_ROOT" ]; then
    printf 'error: cannot find the folder of %s\n' "$0" >&2
    exit 1
fi

# ---------------------------------------------------------------------------------------------
# What is ICEdit's own.

APP_NAME="ICEdit"
REPO_NAME="ICEditApp"
WORKFLOW="$REPO_ROOT/.github/workflows/release.yml"
GLYPHSVG_REPO="${GLYPHSVG_REPO:-$REPO_ROOT/../glyphsvg}"
# What must be committed before a release.
RELEASE_SOURCES=(ICEdit.app Tests ICEdit.thinning-plan.json OMCApplet.entitlements update_icedit.sh .github/workflows/release.yml)
APP_ENVIRONMENT_HELP="  GLYPHSVG_REPO           the glyphsvg checkout (default: ../glyphsvg beside this repository)"

# prepare_helpers <app>: glyphsvg, built from the tag that the Linux release has too, and the fonts.
# update_icedit.sh keeps the fonts the development bundle has, downloads those it lacks, and draws a
# symbol of each. The icedit in the bundle is committed, and ships as it is.
prepare_helpers() {
    local app="$1"
    local tag="$(/usr/bin/sed -n "s/^  GLYPHSVG_TAG: '\([^']*\)'.*/\1/p" "$WORKFLOW" 2>/dev/null)"
    if [ -z "$tag" ]; then
        die "cannot read GLYPHSVG_TAG from $WORKFLOW"
    fi
    /usr/bin/git -C "$GLYPHSVG_REPO" rev-parse --quiet --verify "refs/tags/$tag^{commit}" >/dev/null 2>&1
    local tag_status=$?
    if [ "$tag_status" -ne 0 ]; then
        die "no tag $tag in $GLYPHSVG_REPO: clone https://github.com/abra-code/glyphsvg there, or fetch its tags"
    fi
    printf 'glyphsvg %s from %s\n' "$tag" "$GLYPHSVG_REPO"

    # The tag's own files, whatever the checkout has at the moment.
    local glyphsvg="$WORK_DIR/glyphsvg"
    /bin/mkdir "$glyphsvg"
    local mkdir_status=$?
    if [ "$mkdir_status" -ne 0 ]; then
        die "cannot create $glyphsvg"
    fi
    /usr/bin/git -C "$GLYPHSVG_REPO" archive --format=tar --output="$WORK_DIR/glyphsvg.tar" "refs/tags/$tag"
    local archive_status=$?
    if [ "$archive_status" -ne 0 ]; then
        die "git archive of glyphsvg $tag failed (status $archive_status)"
    fi
    /usr/bin/tar -xf "$WORK_DIR/glyphsvg.tar" -C "$glyphsvg"
    local tar_status=$?
    if [ "$tar_status" -ne 0 ]; then
        die "cannot unpack glyphsvg $tag (status $tar_status)"
    fi
    "$REPO_ROOT/update_icedit.sh" --app="$app" --glyphsvg-repo="$glyphsvg" --skip-icedit --no-codesign
    local update_status=$?
    if [ "$update_status" -ne 0 ]; then
        die "update_icedit.sh failed (status $update_status)"
    fi

    # The SF Symbols list and map are committed, and glyphsvg's build makes them again: a difference
    # means that the repository has those of another glyphsvg.
    local name
    local differs
    for name in names.txt sfmap.plist; do
        /usr/bin/cmp -s "$SOURCE_APP/Contents/Helpers/glyphsvg/$name" "$app/Contents/Helpers/glyphsvg/$name"
        differs=$?
        if [ "$differs" -ne 0 ]; then
            die "Contents/Helpers/glyphsvg/$name of glyphsvg $tag differs from the repository's: run update_icedit.sh with that glyphsvg and commit it"
        fi
    done
    local version="$("$app/Contents/Helpers/glyphsvg/glyphsvg" --version 2>/dev/null)"
    if [ "$version" != "$tag" ]; then
        die "the glyphsvg built from tag $tag says it is version \"$version\""
    fi
}

# check_app <app>: checks of the finished app that only ICEdit needs. None.
check_app() {
    return 0
}

# ---------------------------------------------------------------------------------------------
# From here on the file is the same in ICEditApp, WatchdogApp and ZipApp: change it in all three.

# The finished app build_arch is making. die removes it, so a build that failed its tests or
# checks, or was interrupted, never sits in the release folder signed and looking finished.
BUILDING_APP=""
# The entitlements file build_arch puts beside the app for the signing build; die removes it too.
SIGNING_ENTITLEMENTS=""
WORK_DIR=""

remove_work_dir() {
    if [ -n "$WORK_DIR" ] && [ -d "$WORK_DIR" ]; then
        /bin/rm -rf "$WORK_DIR"
    fi
}
trap remove_work_dir EXIT

die() {
    printf 'error: %s\n' "$1" >&2
    if [ -n "$BUILDING_APP" ] && [ -e "$BUILDING_APP" ]; then
        /bin/rm -rf "$BUILDING_APP"
        local rm_status=$?
        if [ "$rm_status" -ne 0 ] || [ -e "$BUILDING_APP" ]; then
            printf 'error: could not remove the unfinished %s: delete it by hand\n' "$BUILDING_APP" >&2
        else
            printf 'removed the unfinished %s\n' "$BUILDING_APP" >&2
        fi
    fi
    if [ -n "$SIGNING_ENTITLEMENTS" ]; then
        /bin/rm -f "$SIGNING_ENTITLEMENTS"
    fi
    exit 1
}
trap 'die "interrupted"' INT TERM HUP

warn() {
    printf 'warning: %s\n' "$1" >&2
}

step() {
    printf '\n==== %s ====\n' "$1"
}

SOURCE_APP="$REPO_ROOT/$APP_NAME.app"
TESTS_DIR="$REPO_ROOT/Tests"
PLAN="$REPO_ROOT/$APP_NAME.thinning-plan.json"
ENTITLEMENTS="$REPO_ROOT/OMCApplet.entitlements"
DEFAULT_DIST_ROOT="../../Development-Distributions/$REPO_NAME-Distributions"
DIST_ROOT="$REPO_ROOT/$DEFAULT_DIST_ROOT"
IDENTITY=""
ARCHES=""
FORCE="no"
SKIP_TESTS="no"
ALLOW_DIRTY="no"

show_help() {
    /bin/cat <<HELP
Usage: $0 [options]

Builds <dist root>/<version>/<arch>/$APP_NAME.app for arm64 and x86_64, with the embedded Python
thinned, signed with a Developer ID and tested, ready to notarize. The version is
$APP_NAME.app's CFBundleVersion.

Options:
  --arch <arm64|x86_64>   build only this architecture (default: both)
  --identity <name>       signing identity (default: the keychain's only "Developer ID
                          Application" identity)
  --dist-root <folder>    output root (default: $DEFAULT_DIST_ROOT)
  --force                 replace an app already built for this version and architecture
  --skip-tests            do not run Tests/ (a trial build only)
  --allow-dirty           build with uncommitted changes in what the release is made from (a trial
                          build only)
  --help                  show this help

Environment:
  APPLETBUILDER           AppletBuilder.app, or its appletbuilder tool, to build with
$APP_ENVIRONMENT_HELP
HELP
}

require_value() {
    if [ -z "$2" ]; then
        die "$1 needs a value"
    fi
    case "$2" in
        --*) die "$1 needs a value (got the option $2)" ;;
    esac
}

while [ $# -gt 0 ]; do
    case "$1" in
        --help|-h) show_help; exit 0 ;;
        --arch)
            require_value "$1" "${2:-}"
            case "$2" in
                arm64|x86_64) ARCHES="$2" ;;
                *) die "--arch must be arm64 or x86_64, not $2" ;;
            esac
            shift 2
            ;;
        --identity) require_value "$1" "${2:-}"; IDENTITY="$2"; shift 2 ;;
        --dist-root) require_value "$1" "${2:-}"; DIST_ROOT="$2"; shift 2 ;;
        --force) FORCE="yes"; shift ;;
        --skip-tests) SKIP_TESTS="yes"; shift ;;
        --allow-dirty) ALLOW_DIRTY="yes"; shift ;;
        *) show_help >&2; die "unknown option: $1" ;;
    esac
done
if [ -z "$ARCHES" ]; then
    ARCHES="arm64 x86_64"
fi

# ---------------------------------------------------------------------------------------------
step "Checking"

if [ ! -f "$SOURCE_APP/Contents/Info.plist" ]; then
    die "cannot find $APP_NAME.app in the folder above $SCRIPT_DIR"
fi
if [ "$SKIP_TESTS" != "yes" ] && [ ! -d "$TESTS_DIR" ]; then
    die "no Tests/ beside $APP_NAME.app"
fi
if [ ! -f "$ENTITLEMENTS" ]; then
    die "no OMCApplet.entitlements beside $APP_NAME.app"
fi
VERSION="$(/usr/bin/plutil -extract CFBundleVersion raw -o - "$SOURCE_APP/Contents/Info.plist" 2>/dev/null)"
case "$VERSION" in
    ''|*[!0-9.]*) die "$APP_NAME.app/Contents/Info.plist has no usable CFBundleVersion (got \"$VERSION\")" ;;
esac
printf '%s %s\n' "$APP_NAME" "$VERSION"

# Uncommitted changes would ship without a commit to tag. git is optional: a copy of the
# repository without it is built as it is, with a warning.
if [ -x /usr/bin/git ] && [ -e "$REPO_ROOT/.git" ]; then
    changes="$(/usr/bin/git -C "$REPO_ROOT" status --porcelain -- "${RELEASE_SOURCES[@]}" 2>&1)"
    git_status=$?
    if [ "$git_status" -ne 0 ]; then
        die "git status failed: $changes"
    fi
    if [ -n "$changes" ]; then
        printf '%s\n' "$changes" >&2
        if [ "$ALLOW_DIRTY" = "yes" ]; then
            warn "uncommitted changes (going on: --allow-dirty)"
        else
            die "uncommitted changes in what the release is made from: commit them, or pass --allow-dirty for a trial"
        fi
    fi
    printf 'Commit: %s\n' "$(/usr/bin/git -C "$REPO_ROOT" log -1 --format='%h %s')"
else
    warn "not a git checkout: cannot check for uncommitted changes"
fi

# AppletBuilder: $APPLETBUILDER, else the development copy in ../OMC, else /Applications.
APPLETBUILDER_TOOL=""
for candidate in "${APPLETBUILDER:-}" "$REPO_ROOT/../OMC/Distribution/AppletBuilder.app" /Applications/AppletBuilder.app; do
    if [ -z "$candidate" ]; then
        continue
    fi
    if [ -d "$candidate" ] && [ -x "$candidate/Contents/Resources/Agents/appletbuilder" ]; then
        APPLETBUILDER_TOOL="$candidate/Contents/Resources/Agents/appletbuilder"
        break
    fi
    if [ -f "$candidate" ] && [ -x "$candidate" ]; then
        APPLETBUILDER_TOOL="$candidate"
        break
    fi
    if [ "$candidate" = "${APPLETBUILDER:-}" ]; then
        die "APPLETBUILDER is neither AppletBuilder.app nor its appletbuilder tool: $candidate"
    fi
done
if [ -z "$APPLETBUILDER_TOOL" ]; then
    die "no AppletBuilder.app: set APPLETBUILDER, or put it in ../OMC/Distribution or /Applications"
fi
APPLETBUILDER_APP="${APPLETBUILDER_TOOL%/Contents/Resources/Agents/appletbuilder}"
ab_version="$(/usr/bin/plutil -extract CFBundleVersion raw -o - "$APPLETBUILDER_APP/Contents/Info.plist" 2>/dev/null)"
printf 'AppletBuilder %s: %s\n' "${ab_version:-?}" "$APPLETBUILDER_APP"

# The thinning plan names modules of one Python version. Applied to another it would leave the
# modules that are new there, and say nothing.
if [ ! -f "$PLAN" ]; then
    die "no thinning plan $PLAN: write it with \"appletbuilder thin-python plan $APP_NAME.app\" and commit it"
fi
plan_python="$(/usr/bin/plutil -extract python.version raw -o - "$PLAN" 2>/dev/null)"
ab_python_banner="$("$APPLETBUILDER_APP/Contents/Library/Python/bin/python3" -B -V 2>/dev/null)"
ab_python="${ab_python_banner#Python }"
case "$ab_python" in
    [0-9]*.[0-9]*.*) ;;
    *) die "cannot read the version of the Python in $APPLETBUILDER_APP (got \"$ab_python_banner\")" ;;
esac
if [ "${plan_python%.*}" != "${ab_python%.*}" ]; then
    die "$APP_NAME.thinning-plan.json is for Python ${plan_python:-?}, and AppletBuilder has $ab_python: build $APP_NAME.app with --update-python, write a new plan with \"appletbuilder thin-python plan $APP_NAME.app\", and commit it"
fi
printf 'Python %s, thinning plan for %s\n' "$ab_python" "$plan_python"

# The signing identity: the one named, or the keychain's only Developer ID Application identity.
identities="$(/usr/bin/security find-identity -v -p codesigning 2>/dev/null | /usr/bin/sed -n 's/.*"\(Developer ID Application: .*\)".*/\1/p' | /usr/bin/awk '!seen[$0]++')"
if [ -z "$IDENTITY" ]; then
    identity_count="$(printf '%s' "$identities" | /usr/bin/grep -c .)"
    if [ "$identity_count" = "0" ]; then
        die "no \"Developer ID Application\" identity in the keychain (or the keychain is locked)"
    fi
    if [ "$identity_count" != "1" ]; then
        printf '%s\n' "$identities" >&2
        die "more than one \"Developer ID Application\" identity: name one with --identity"
    fi
    IDENTITY="$identities"
else
    case "$IDENTITY" in
        "Developer ID Application: "*) ;;
        *) die "--identity must be a \"Developer ID Application: ...\" identity, for notarization" ;;
    esac
    found="$(printf '%s\n' "$identities" | /usr/bin/grep -c -x -F -- "$IDENTITY")"
    if [ "$found" = "0" ]; then
        die "no identity \"$IDENTITY\" in the keychain"
    fi
fi
printf 'Identity: %s\n' "$IDENTITY"

# Which architectures can run here, for the tests.
HOST_ARCH="$(/usr/bin/uname -m)"
can_run_arch() {
    if [ "$1" = "$HOST_ARCH" ]; then
        return 0
    fi
    if [ "$1" = "x86_64" ] && [ "$HOST_ARCH" = "arm64" ]; then
        /usr/bin/arch -x86_64 /usr/bin/true >/dev/null 2>&1
        local rosetta_status=$?
        return "$rosetta_status"
    fi
    return 1
}

/bin/mkdir -p "$DIST_ROOT"
mkdir_status=$?
if [ "$mkdir_status" -ne 0 ]; then
    die "cannot create the dist root $DIST_ROOT"
fi
DIST_ROOT="$(CDPATH= cd -P -- "$DIST_ROOT" && pwd)"
if [ -z "$DIST_ROOT" ]; then
    die "cannot enter the dist root"
fi
RELEASE_DIR="$DIST_ROOT/$VERSION"
printf 'Output: %s\n' "$RELEASE_DIR"

for arch in $ARCHES; do
    if [ -e "$RELEASE_DIR/$arch/$APP_NAME.app" ] && [ "$FORCE" != "yes" ]; then
        die "$RELEASE_DIR/$arch/$APP_NAME.app exists: pass --force to replace it"
    fi
done

WORK_DIR="$(/usr/bin/mktemp -d "${TMPDIR:-/tmp}/make-mac-release.XXXXXX")"
if [ -z "$WORK_DIR" ] || [ ! -d "$WORK_DIR" ]; then
    die "cannot create a work folder"
fi

# ---------------------------------------------------------------------------------------------
# prepare_universal_app: steps 1-4, the app both architectures are made from, in the work folder.
UNIVERSAL_APP="$WORK_DIR/$APP_NAME.app"
prepare_universal_app() {
    step "Copying $APP_NAME.app"
    /usr/bin/ditto "$SOURCE_APP" "$UNIVERSAL_APP"
    local ditto_status=$?
    if [ "$ditto_status" -ne 0 ]; then
        die "cannot copy $SOURCE_APP to $UNIVERSAL_APP"
    fi
    # Finder's folder settings would be sealed into the signature and shipped.
    /usr/bin/find "$UNIVERSAL_APP" -name .DS_Store -type f -delete
    local find_status=$?
    if [ "$find_status" -ne 0 ]; then
        die "cannot remove the .DS_Store files from the copy"
    fi
    # AppletBuilder puts both back: build keeps a Python that is there already, and the development
    # bundle's may be thinned, older, or have packages installed for a trial.
    /bin/rm -rf "$UNIVERSAL_APP/Contents/Library/Python" "$UNIVERSAL_APP/Contents/Library/Packages"
    local rm_status=$?
    if [ "$rm_status" -ne 0 ]; then
        die "cannot remove the development bundle's Python from the copy"
    fi

    step "Building with AppletBuilder"
    # --force: the engine (Command.framework and the executable) always comes from this
    # AppletBuilder. Without it, build keeps the bundle's own engine when the versions are
    # equal, which could ship a local engine build left in the development bundle.
    "$APPLETBUILDER_TOOL" build "$UNIVERSAL_APP" --force
    local build_status=$?
    # Validation warnings leave the status at 0; 2 is a usage error, 1 a failed build.
    if [ "$build_status" -ne 0 ]; then
        die "appletbuilder build failed (status $build_status)"
    fi

    # After the build, which puts in the Python that a helper may need, and before the thinning, which
    # takes pip out of it. The builds for each architecture sign what is added here.
    step "Helpers"
    prepare_helpers "$UNIVERSAL_APP"

    step "Thinning Python"
    "$APPLETBUILDER_TOOL" thin-python apply "$UNIVERSAL_APP" --plan "$PLAN"
    local thin_status=$?
    if [ "$thin_status" -ne 0 ]; then
        die "$APP_NAME.thinning-plan.json could not be applied (status $thin_status): when $APP_NAME imports something new, write a new plan with \"appletbuilder thin-python plan $APP_NAME.app\" and commit it"
    fi
}

# check_programs <app> <arch>: every program and library in the app is for this architecture alone,
# and is signed on its own as notarization requires. lipo reads nothing from the other files
# (scripts, data) and they are skipped.
check_programs() {
    local app="$1"
    local arch="$2"
    local wrong=""
    local count=0
    local file
    local file_arch
    local signature
    while IFS= read -r file; do
        file_arch="$(/usr/bin/lipo -archs "$file" 2>/dev/null)"
        if [ -z "$file_arch" ]; then
            continue
        fi
        count=$((count + 1))
        if [ "$file_arch" != "$arch" ]; then
            wrong="$wrong
  $file: for $file_arch"
        fi
        signature="$(/usr/bin/codesign -d --verbose=2 "$file" 2>&1)"
        case "$signature" in
            *"Authority=Developer ID Application:"*) ;;
            *) wrong="$wrong
  $file: not signed with a Developer ID Application identity" ;;
        esac
        case "$signature" in
            *"(runtime)"*) ;;
            *) wrong="$wrong
  $file: no hardened runtime" ;;
        esac
        case "$signature" in
            *"Timestamp="*) ;;
            *) wrong="$wrong
  $file: no secure timestamp" ;;
        esac
    done <<FILES
$(/usr/bin/find "$app" -type f \( -perm +111 -o -name '*.dylib' -o -name '*.so' \))
FILES
    if [ -n "$wrong" ]; then
        die "programs in $app that cannot ship:$wrong"
    fi
    if [ "$count" -eq 0 ]; then
        die "found no programs in $app"
    fi
    printf '%s programs and libraries: all %s, Developer ID, hardened runtime, timestamp\n' "$count" "$arch"
}

# build_arch <arch>: steps 5-7 for one architecture.
build_arch() {
    local arch="$1"
    local arch_dir="$RELEASE_DIR/$arch"
    local app="$arch_dir/$APP_NAME.app"

    step "$arch: building with AppletBuilder"
    if [ -e "$app" ]; then
        /bin/rm -rf "$app"
        local rm_status=$?
        if [ "$rm_status" -ne 0 ] || [ -e "$app" ]; then
            die "cannot remove the earlier build $app"
        fi
    fi
    BUILDING_APP="$app"
    /bin/mkdir -p "$arch_dir"
    local mkdir_status=$?
    if [ "$mkdir_status" -ne 0 ]; then
        die "cannot create $arch_dir"
    fi
    /usr/bin/ditto "$UNIVERSAL_APP" "$app"
    local ditto_status=$?
    if [ "$ditto_status" -ne 0 ]; then
        die "cannot copy $UNIVERSAL_APP to $app"
    fi
    # AppletBuilder signs with the .entitlements file beside the app, and with its own when there is none.
    local app_entitlements="$arch_dir/OMCApplet.entitlements"
    SIGNING_ENTITLEMENTS="$app_entitlements"
    /bin/cp "$ENTITLEMENTS" "$app_entitlements"
    local cp_status=$?
    if [ "$cp_status" -ne 0 ]; then
        die "cannot copy $ENTITLEMENTS to $arch_dir"
    fi
    # Without --force: the engine is this AppletBuilder's already.
    "$APPLETBUILDER_TOOL" build "$app" --thin "$arch" --identity "$IDENTITY"
    local build_status=$?
    /bin/rm -f "$app_entitlements"
    SIGNING_ENTITLEMENTS=""
    if [ "$build_status" -ne 0 ]; then
        die "appletbuilder build failed for $arch (status $build_status)"
    fi

    step "$arch: testing"
    if [ "$SKIP_TESTS" = "yes" ]; then
        warn "tests skipped (--skip-tests)"
    else
        local can_run
        can_run_arch "$arch"
        can_run=$?
        if [ "$can_run" -ne 0 ]; then
            warn "this Mac cannot run $arch: its tests are skipped"
        else
            "$APPLETBUILDER_TOOL" test "$app" --tests "$TESTS_DIR"
            local test_status=$?
            if [ "$test_status" -ne 0 ]; then
                die "the tests failed for $arch (status $test_status)"
            fi
        fi
    fi

    # After the tests, so that a file they left in the app is found too.
    step "$arch: checking"
    /usr/bin/codesign --verify --deep --strict "$app"
    local verify_status=$?
    if [ "$verify_status" -ne 0 ]; then
        die "the signature of $app does not verify"
    fi
    check_programs "$app" "$arch"
    check_app "$app" "$arch"
    BUILDING_APP=""
}

prepare_universal_app
for arch in $ARCHES; do
    build_arch "$arch"
done

# ---------------------------------------------------------------------------------------------
step "Done"
for arch in $ARCHES; do
    app_size="$(/usr/bin/du -sh "$RELEASE_DIR/$arch/$APP_NAME.app" | /usr/bin/cut -f1 | /usr/bin/tr -d ' ')"
    python_size="$(/usr/bin/du -sh "$RELEASE_DIR/$arch/$APP_NAME.app/Contents/Library/Python" | /usr/bin/cut -f1 | /usr/bin/tr -d ' ')"
    printf '  %s (%s, of which Python %s)\n' "$RELEASE_DIR/$arch/$APP_NAME.app" "$app_size" "$python_size"
done
/bin/cat <<NEXT

To notarize and staple one (with your notarytool keychain profile), in its folder:
  /usr/bin/ditto -c -k --keepParent $APP_NAME.app ${APP_NAME}_<arch>_${VERSION}_macOS.zip
  /usr/bin/xcrun notarytool submit ${APP_NAME}_<arch>_${VERSION}_macOS.zip --keychain-profile <profile> --wait
  /usr/bin/xcrun stapler staple $APP_NAME.app
then zip the stapled app again for the release.
NEXT
exit 0
