"""Installs once more in a real terminal, because the eye is only drawn where a person can see it."""

import fcntl
import os
import pty
import struct
import subprocess
import sys
import termios
import time

process, line = pty.fork()
if not process:
    time.sleep(.5)
    os.environ.update(TERM="xterm-256color", LC_ALL="en_US.UTF-8", ISLAM_NO_OPEN="1")
    os.environ.pop("NO_COLOR", None)
    os.execvp("sh", ["sh", "-c", 'eval "$SCRIPT" | sh'])
fcntl.ioctl(line, termios.TIOCSWINSZ, struct.pack("HHHH", 30, 120, 0, 0))
said, began = b"", time.monotonic()
while time.monotonic() - began < 300:
    try:
        part = os.read(line, 65536)
    except OSError:
        break
    if not part:
        break
    said += part
code = os.waitstatus_to_exitcode(os.waitpid(process, 0)[1])
pictures = said.count(b"\x1b[?2026h")
after = said.rsplit(b"\x1b[?1049l", 1)[-1].decode("utf-8", "replace")
print(f"code {code}, {pictures} pictures in {time.monotonic() - began:.0f} seconds. After the eye:{after}")
if code or pictures < 20 or "▀".encode() not in said or b"3 of 3" not in said or "Installed." not in after:
    sys.exit(f"The eye was not drawn, or the installation failed: {said[-1500:]!r}")
if subprocess.run(["pgrep", "-f", "folder=.*parent="], capture_output=True).stdout:
    sys.exit("The eye is still running.")
