#!/bin/sh
# Installs Islam Space Orchestrator on Linux and macOS and opens it. Run it again to update.
#
#   curl -LsSf https://eng-islam-mohamed.github.io/islam-space-orchestrator/install.sh | sh
#
# Nothing is needed first. uv (https://docs.astral.sh/uv/) brings a private copy of
# Python, so the Python already on the computer is neither used nor changed.
# No administrator rights are needed.
#
# ISLAM_NO_OPEN=1        installs without opening the app
# UV_NO_MODIFY_PATH=1    leaves PATH alone
set -eu

fail() { printf '\n%s\n' "$1" >&2; exit 1; }

find_uv() {
    for place in "${UV_INSTALL_DIR:-$HOME/.local/bin}/uv" "$HOME/.local/bin/uv" "$(command -v uv || true)"; do
        [ -n "$place" ] && [ -x "$place" ] || continue
        # An older uv does not know Python 3.14.
        version=$("$place" --version 2>/dev/null | sed -n 's/^uv \([0-9]*\)\.\([0-9]*\).*/\1 \2/p')
        [ -n "$version" ] || continue
        if [ "${version% *}" -gt 0 ] || [ "${version#* }" -ge 10 ]; then printf '%s\n' "$place"; return; fi
    done
}

main() {
    printf '\nInstalling Islam Space Orchestrator. This takes a minute or two.\n'
    uv=$(find_uv)
    if [ -z "$uv" ]; then
        command -v curl >/dev/null || fail 'curl is missing. Install curl, then run the same command again.'
        curl -LsSf https://astral.sh/uv/install.sh | sh || true
        uv=$(find_uv)
        [ -n "$uv" ] || fail 'uv could not be installed. Check your internet connection, then run the same command again.'
    fi

    bin=$("$uv" tool dir --bin)
    set -- tool install --managed-python --python 3.14 --upgrade "${ISLAM_PACKAGE:-islam-space-orchestrator}"
    # The second try replaces a damaged copy, or one that another tool put in the same place.
    PATH="$bin:$PATH" "$uv" "$@" || PATH="$bin:$PATH" "$uv" "$@" --force ||
        fail 'The installation did not finish. Check your internet connection, then run the same command again.'
    if [ -z "${UV_NO_MODIFY_PATH:-}" ]; then
        "$uv" tool update-shell || printf 'Add this folder to PATH: %s\n' "$bin"
    fi

    # A terminal reads PATH once, when it opens. An older copy can also come first in it.
    if [ "$(command -v islam || true)" = "$bin/islam" ]; then next='type'; else next='open a new terminal and type'; fi
    printf '\nInstalled. To open it next time, %s:\n  islam start\n\n' "$next"
    # The script itself arrives through standard input, so the app needs the real keyboard.
    if [ -z "${ISLAM_NO_OPEN:-}" ] && [ -t 1 ] && (: </dev/tty) 2>/dev/null; then
        "$bin/islam" space orchestrator </dev/tty
    fi
}

main
