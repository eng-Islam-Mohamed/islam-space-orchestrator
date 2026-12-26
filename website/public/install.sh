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
# ISLAM_NO_MOTION=1      shows the steps as plain text, without the moving eye
set -eu

# The red eye that opens while the app installs. It runs beside the installation and only draws.
# Where it cannot be shown, the steps appear as plain text and nothing else changes.
eye=''
eye_job=''

open_eye() {
    [ -z "${ISLAM_NO_MOTION:-}${NO_COLOR:-}" ] && [ -t 1 ] || return 0
    case "${LC_ALL:-${LC_CTYPE:-${LANG:-}}}" in *[Uu][Tt][Ff]*) ;; *) return 0 ;; esac
    case "${COLORTERM:-}:${TERM:-}" in truecolor:* | 24bit:*) colours=24 ;; *256color*) colours=8 ;; *) return 0 ;; esac
    command -v awk >/dev/null && command -v mktemp >/dev/null || return 0
    size=$(stty size </dev/tty 2>/dev/null) || return 0
    [ "${size% *}" -ge 20 ] && [ "${size#* }" -ge 60 ] || return 0
    folder=$(mktemp -d 2>/dev/null) || return 0
    echo 1 >"$folder/step"
    : >"$folder/log"
    awk -v folder="$folder" -v colours="$colours" -v rows="${size% *}" -v cols="${size#* }" -v parent="$$" "$drawing" </dev/null 2>/dev/null &
    eye_job=$!
    eye=$folder
    trap 'close_eye; exit 129' HUP
    trap 'close_eye; exit 130' INT
    trap 'close_eye; exit 143' TERM
    trap close_eye EXIT
}

# Closes the eye and gives the window back. After an installation it first opens fully.
close_eye() {
    [ -n "$eye" ] || return 0
    folder=$eye
    eye=''
    if [ "${1:-}" = installed ]; then echo 4 >"$folder/step"; else kill "$eye_job" 2>/dev/null || true; fi
    wait "$eye_job" 2>/dev/null || true
    printf '\033[0m\033[?25h\033[?1049l'
    [ "${1:-}" != failed ] || cat "$folder/log" >&2
    rm -rf "$folder"
}

show_step() {
    if [ -n "$eye" ] && ! kill -0 "$eye_job" 2>/dev/null; then close_eye; fi
    if [ -n "$eye" ]; then echo "$1" >"$eye/step"; else printf '  %s of 3  %s\n' "$1" "$2"; fi
}

# Runs a command. While the eye is open its words are kept, and shown when something goes wrong.
quietly() {
    if [ -n "$eye" ]; then "$@" >>"$eye/log" 2>&1; else "$@"; fi
}

drawing='
function heat(v,   k, f) {
    for (k = 1; k < 6 && v > stop[k + 1]; k++);
    f = (v - stop[k]) / (stop[k + 1] - stop[k])
    red = int(r[k] + (r[k + 1] - r[k]) * f); green = int(g[k] + (g[k + 1] - g[k]) * f); blue = int(b[k] + (b[k + 1] - b[k]) * f)
}
function level(v) { return v < 48 ? 0 : v < 115 ? 1 : int((v - 35) / 40) }
function name(v) {
    heat(v)
    return colours == 24 ? "2;" red ";" green ";" blue : "5;" (16 + 36 * level(red) + 6 * level(green) + level(blue))
}
function abs(v) { return v < 0 ? -v : v }
function least(v, w) { return v < w ? v : w }
function most(v, w) { return v > w ? v : w }
function repeat(sign, times,   s) { s = ""; while (times-- > 0) s = s sign; return s }
function measure(   size, part) {
    if ((look_up | getline size) < 1 || size + 0 < 1) size = rows " " cols
    close(look_up)
    split(size, part, " ")
    if (high && part[1] == rows && part[2] == cols) return
    rows = part[1]; cols = part[2]
    # Everything that depends on the size of the window is worked out once.
    high = most(5, least(17, least((rows - 11) / 1.15, cols * 0.15))); long = high * 2.6; round = high * 0.98
    wide = int(least(cols - 2, 2 * long + 14)); deep = 2 * int(high + 3.5); cx = wide / 2 - 0.5; cy = deep / 2 - 0.5
    left = int((cols - wide) / 2) + 1; first = int(most(1, (rows - deep / 2 - 9) / 2))
    middle = int(round + 1); box = 2 * middle + 1
    for (y = 0; y < box; y++) for (x = 0; x < box; x++) {
        dx = x - middle; dy = y - middle; part_ = sqrt(dx * dx + dy * dy) / round
        if (part_ >= 1) { iris[x, y] = -1; continue }
        turn = int((atan2(dy, dx) / 6.28319 + 0.5) * 255)
        v = 262 - 150 * part_ + (ring[(turn + int(part_ * 6)) % 256] - 0.5) * 230 * (0.35 + part_ * (1 - part_) * 3)
        if (part_ > 0.84) v *= 0.16 + 0.84 * (1 - part_) / 0.16
        bend = 1 - (dy / (round * 0.9)) * (dy / (round * 0.9))
        if (bend > 0) {
            edge = abs(dx) - round * 0.15 * bend
            if (edge < 0) v = 0; else if (edge < 1.3) v += (255 - v) * (1.3 - edge) / 1.3
        }
        gx = dx + round * 0.36; gy = dy + round * 0.42
        if (gx * gx + gy * gy * 1.6 < round * round * 0.017) v = 255
        iris[x, y] = most(0, least(255, v))
    }
    for (x = 0; x < wide; x++) {
        u = abs((x - cx) / long); bow[x] = 0
        if (u < 1) { bow[x] = exp(1.38 * log(1 - u * u)); fade[x] = 1; thin[x] = 1 - 0.45 * u }
        else { v = most(0, 1 - (u - 1) * long / 6); fade[x] = v * v; thin[x] = 0.55 }
    }
    for (i = 0; i < 400; i++) { glow[i] = exp(-i / 4 / (high * 0.2)); rim[i] = exp(-i / 4 / 0.9) }
    printf "\033[48;%sm\033[2J", colour[0]
}
function words(row, line, tone) {
    if (length(line) < cols) printf "\033[0;48;%sm\033[%d;1H\033[2K\033[%d;%dH\033[38;%sm%s", colour[0], row, row, int((cols - length(line)) / 2) + 1, tone, line
}
BEGIN {
    split("0 45 95 150 195 228 255", stop, " "); split("3 44 118 208 255 255 255", r, " "); split("1 2 4 18 92 186 246", g, " "); split("3 8 12 14 22 74 220", b, " ")
    says[1] = "Something is sleeping in here."; says[2] = "It has heard you."; says[3] = says[4] = "It is opening its eye."
    names[1] = "The installer"; names[2] = "Python, the app and its libraries"; names[3] = names[4] = "Checking"
    split("0 0.1 0.9 1 1", from, " "); split("5 30 4 1", usual, " "); split("0 0 -1 1 0 0.7 -0.6", spot, " ")
    for (i = 0; i < 32; i++) colour[i] = name(i * 255 / 31)
    seed = 7; split("13 41 88", turns, " ")
    for (j = 1; j <= 3; j++) {
        for (i = 0; i < turns[j]; i++) { seed = seed * 16807 % 2147483647; knot[i] = seed / 2147483647 }
        for (i = 0; i < 256; i++) { p = i * turns[j] / 256; k = int(p); f = p - k; ring[i] += (knot[k] * (1 - f) + knot[(k + 1) % turns[j]] * f) / 3 }
    }
    look_up = "{ stty size </dev/tty; } 2>/dev/null"
    pause = "sleep 0.05 && kill -0 " parent " 2>/dev/null"; pass = 0.075
    printf "\033[?1049h\033[?25l"
    for (frame = 0; frame < 24000; frame++) {
        if (frame % 20 == 0) measure()
        t = frame * pass
        if ((getline line < (folder "/step")) < 1) break
        close(folder "/step")
        if (line != step) { step = line + 0; began = t }
        since = t - began; breath = 0.5 + 0.5 * sin(t * 2.1); look = 0; power = 0.8 + 0.2 * breath
        if (step == 1) {
            goal = 0; power = 0.35 + 0.45 * breath; twitch = since % 6.5
            if (twitch > 5.1) goal = 0.13 * sin((twitch - 5.1) / 1.4 * 3.14159)
        } else if (step == 2) {
            goal = 0.44 * (1 - exp(-since / 5)) + 0.03 * breath
            turn = int(since / 2.3); go = least(1, (since / 2.3 - turn) / 0.18); go = go * go * (3 - 2 * go)
            look = spot[turn % 7 + 1] + (spot[(turn + 1) % 7 + 1] - spot[turn % 7 + 1]) * go
        } else goal = 0.95
        open += (goal - open) * least(1, pass * 4.5); lids = open
        if (step == 2 && since % 5.3 > 5) lids *= 1 - sin((since % 5.3 - 5) / 0.3 * 3.14159)
        if (step == 4) {
            # Installed. It looks at you, and shuts: the app opens next.
            if (since > 1.7) lids *= most(0, 1 - (since - 1.7) / 0.25)
            if (since > 2) power *= most(0, 1 - (since - 2) / 0.5)
            if (since > 2.6) break
        }
        goal = from[step] + (from[step + 1] - from[step]) * (1 - exp(-since / usual[step])); bar += (goal - bar) * least(1, pass * 3)
        ix = int(cx + look * long * 0.34) - middle; iy = int(cy) - middle
        for (x = 0; x < wide; x++) {
            up = cy - high * lids * bow[x] - 0.3; down = cy + high * 0.9 * lids * bow[x] + 0.3
            f = fade[x] * power; hot = 215 * thin[x]; qx = x - ix
            for (y = 0; y < deep; y++) {
                if (y > up && y < down) {
                    v = -1; qy = y - iy
                    if (qx >= 0 && qx < box && qy >= 0 && qy < box) v = iris[qx, qy]
                    if (v < 0) v = 36
                    d = y - up; if (down - y < d) d = down - y
                    if (d < 4) v = v * (0.3 + 0.175 * d) + hot * rim[int(d * 4)]
                } else {
                    k = int((y <= up ? up - y : y - down) * 4)
                    v = (105 * glow[k] + hot * rim[k]) * f
                }
                k = int(v * 0.1215686 + 0.5); map[x, y] = k > 31 ? 31 : k
            }
        }
        printf "\033[?2026h"
        for (y = 0; y < deep; y += 2) {
            line = sprintf("\033[%d;%dH", first + y / 2, left); last = ""
            for (x = 0; x < wide; x++) {
                k = "\033[38;" colour[map[x, y]] ";48;" colour[map[x, y + 1]] "m"
                if (k != last) { line = line k; last = k }
                line = line "\342\226\200"
            }
            printf "%s", line
        }
        # What it feels like, how far it is, and what really happens now.
        row = first + deep / 2 + 1
        line = substr(says[step], 1, step == 4 ? 99 : int(since * 26)); words(row, line repeat(" ", length(says[step]) - length(line)), colour[27])
        words(row + 4, least(3, step) " of 3   " names[step], colour[22])
        words(row + 6, "Installing Islam Space Orchestrator. This takes a minute or two.", colour[13])
        width = least(48, cols - 6); done = int(width * least(1, bar)); if (step == 4 && since > 0.8) done = width
        printf "\033[%d;%dH\033[38;%sm%s\033[38;%sm%s\033[?2026l", row + 2, int((cols - width) / 2) + 1, colour[18], repeat("\342\226\204", done), colour[7], repeat("\342\226\204", width - done)
        fflush()
        if (system(pause) != 0) break
    }
    printf "\033[0m\033[?25h\033[?1049l"
    fflush()
}'

fail() { close_eye failed; printf '\n%s\n' "$1" >&2; exit 1; }

find_uv() {
    for place in "${UV_INSTALL_DIR:-$HOME/.local/bin}/uv" "$HOME/.local/bin/uv" "$(command -v uv || true)"; do
        [ -n "$place" ] && [ -x "$place" ] || continue
        # An older uv does not know Python 3.14.
        version=$("$place" --version 2>/dev/null | sed -n 's/^uv \([0-9]*\)\.\([0-9]*\).*/\1 \2/p')
        [ -n "$version" ] || continue
        if [ "${version% *}" -gt 0 ] || [ "${version#* }" -ge 10 ]; then printf '%s\n' "$place"; return; fi
    done
}

get_uv() { curl -LsSf https://astral.sh/uv/install.sh | sh; }

main() {
    printf '\nInstalling Islam Space Orchestrator. This takes a minute or two.\n'
    open_eye
    show_step 1 'The installer'
    uv=$(find_uv)
    if [ -z "$uv" ]; then
        command -v curl >/dev/null || fail 'curl is missing. Install curl, then run the same command again.'
        quietly get_uv || true
        uv=$(find_uv)
        [ -n "$uv" ] || fail 'uv could not be installed. Check your internet connection, then run the same command again.'
    fi

    show_step 2 'Python, the app and its libraries'
    bin=$("$uv" tool dir --bin)
    set -- tool install --managed-python --python 3.14 --upgrade "${ISLAM_PACKAGE:-islam-space-orchestrator}"
    # The second try replaces a damaged copy, or one that another tool put in the same place.
    quietly env PATH="$bin:$PATH" "$uv" "$@" || quietly env PATH="$bin:$PATH" "$uv" "$@" --force ||
        fail 'The installation did not finish. Check your internet connection, then run the same command again.'
    show_step 3 'Checking'
    note=''
    if [ -z "${UV_NO_MODIFY_PATH:-}" ]; then
        quietly "$uv" tool update-shell || note="Add this folder to PATH: $bin"
    fi

    # A terminal reads PATH once, when it opens. An older copy can also come first in it.
    if [ "$(command -v islam || true)" = "$bin/islam" ]; then next='type'; else next='open a new terminal and type'; fi
    close_eye installed
    [ -z "$note" ] || printf '%s\n' "$note"
    printf '\nInstalled. To open it next time, %s:\n  islam start\n\n' "$next"
    # The script itself arrives through standard input, so the app needs the real keyboard.
    if [ -z "${ISLAM_NO_OPEN:-}" ] && [ -t 1 ] && (: </dev/tty) 2>/dev/null; then
        "$bin/islam" space orchestrator </dev/tty
    fi
}

main
