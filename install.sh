#!/usr/bin/env bash
set -euo pipefail

APP_ID="io.github.codexis.codexusage"
PACKAGE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/package"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/plasma/plasmoids/$APP_ID"

if ! command -v kpackagetool6 >/dev/null; then
    echo "Codex Usage requires kpackagetool6 (Plasma 6)." >&2
    exit 1
fi

reinstall() {
    # Stage on the same filesystem so a failed package check leaves the old build in place.
    stage=$(mktemp -d "$(dirname "$INSTALL_DIR")/.$APP_ID.XXXXXXXX")
    trap 'if [[ ! -e "$stage/previous" ]]; then rm -rf -- "$stage"; fi' EXIT
    kpackagetool6 --type Plasma/Applet --packageroot "$stage" --install "$PACKAGE" >/dev/null
    test -f "$stage/$APP_ID/metadata.json"
    mv -T -- "$INSTALL_DIR" "$stage/previous"
    if ! mv -T -- "$stage/$APP_ID" "$INSTALL_DIR"; then
        mv -T -- "$stage/previous" "$INSTALL_DIR" || echo "Previous build saved at $stage/previous" >&2
        exit 1
    fi
    rm -rf -- "$stage/previous"
}

restart_shell() {
    # A running plasmashell keeps the old QML in memory. Quit it only if it can be started again.
    if command -v kquitapp6 >/dev/null && command -v kstart >/dev/null; then
        echo "Restarting plasmashell"
        if kquitapp6 plasmashell; then
            kstart plasmashell
        fi
    else
        echo "Restart plasmashell or log in again to load the new version"
    fi
}

case "${1:-}" in
    --remove)
        exec kpackagetool6 --type Plasma/Applet --remove "$APP_ID"
        ;;
    "")
        # Allow reinstalling a local build with the same version.
        if [[ -d "$INSTALL_DIR" ]]; then
            reinstall
        else
            kpackagetool6 --type Plasma/Applet --install "$PACKAGE"
        fi
        echo "Add Widgets → Codex Usage"
        echo "To preview the installed widget, run plasmawindowed $APP_ID"
        restart_shell
        ;;
    *)
        echo "Usage: $0 [--remove]" >&2
        exit 2
        ;;
esac
