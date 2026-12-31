import pathlib
import subprocess

# Windows reads a batch file with its own line endings.
script = pathlib.Path("greet.bat")
script.write_bytes(script.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
say = lambda *words: subprocess.run(["cmd", "/c", ".\\greet.bat", *words], capture_output=True, text=True).stdout.strip()
assert (say(), say("Sara")) == ("Hello world", "Hello Sara")
print("RIGHT")
