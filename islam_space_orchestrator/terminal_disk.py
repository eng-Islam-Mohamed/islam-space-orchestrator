"""Textual screen for linked folders. Writes need a preview and a separately labelled button."""

import asyncio

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, RichLog, Static

from .messages import PROBLEMS, explain
from .workspace import Workspace

CYAN, GOLD, GREEN, RED, DIM = "#78dff4", "#ffcd62", "#61efa1", "#ff777c", "#9cb2c1"


class DiskDialog(ModalScreen):
    """Link, preview, write and roll back. The default focus is always Cancel."""

    BINDINGS = [("escape", "close", "Close")]

    def __init__(self):
        super().__init__()
        self.preview = None
        self.found = None
        self.last = None

    @property
    def space(self) -> Workspace:
        return Workspace(self.app.engine.store)

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog", classes="disk-dialog"):
            yield Static("SAVE FIXES TO YOUR FOLDER", classes="dialog-title")
            yield Static("", id="disk-state")
            yield Input(placeholder="Absolute folder path to link, e.g. D:\\Projects\\shop", id="disk-path")
            with Horizontal(classes="dialog-actions"):
                yield Button("Check folder", id="disk-inspect")
                yield Button("Link this folder", id="disk-link", disabled=True)
                yield Button("Preview changes", id="disk-preview")
                yield Button("Refresh link", id="disk-refresh")
                yield Button("Recover", id="disk-recover")
            yield RichLog(id="disk-log", wrap=True, markup=False, highlight=False)
            with Horizontal(classes="dialog-actions"):
                yield Button("Cancel", id="disk-cancel", variant="primary")
                yield Button("Save to folder", id="disk-write", variant="warning", disabled=True)
                yield Button("Undo last save", id="disk-rollback-preview", disabled=True)

    def on_mount(self):
        self.paint_status()
        if self.app.project_id and self.app.run_id:
            self.say("1. Preview changes shows every file that would change, and tests it again.\n"
                     "2. The save button then names your folder. Nothing is written before you press it.\n"
                     "3. Undo last save puts the files back.", DIM)
        self.query_one("#disk-cancel", Button).focus()

    def say(self, value, style=""):
        self.query_one("#disk-log", RichLog).write(Text(value, style=style) if isinstance(value, str) else value)

    def paint_status(self):
        app = self.app
        label = self.query_one("#disk-state", Static)
        if not app.project_id:
            label.update(Text("No project yet. Type its folder below, press Check folder, then Link.", style=DIM))
            return
        status = self.space.status(app.project_id)
        tone = GREEN if status["state"] == "linked" else RED if status["state"] == "recovery_required" else GOLD
        label.update(Text.assemble(("State  ", DIM), (status["label"], f"bold {tone}"), "   ",
                                   (status.get("root", ""), CYAN), "\n", (status.get("detail", ""), DIM)))
        # Linking stays available so another folder can be linked as a new project at any time.
        linked = status["state"] != "snapshot_only"
        self.query_one("#disk-path", Input).placeholder = ("Link another folder: absolute path, e.g. D:\\Projects\\shop" if linked
                                                           else "Absolute folder path to link, e.g. D:\\Projects\\shop")
        self.query_one("#disk-link", Button).disabled = not self.found
        self.query_one("#disk-preview", Button).display = linked
        self.query_one("#disk-preview", Button).disabled = not (status["eligible"] and app.run_id)
        self.query_one("#disk-refresh", Button).display = status["state"] in {"changed_on_disk", "snapshot_edited"}
        self.query_one("#disk-recover", Button).display = status["state"] == "recovery_required"
        latest = next((t for t in status.get("transactions", []) if t["status"] == "committed"), None)
        self.last = latest["id"] if latest and latest["kind"] == "write" and not latest.get("rolled_back") else None
        self.query_one("#disk-rollback-preview", Button).disabled = not self.last

    def show(self, preview):
        self.preview = preview
        log = self.query_one("#disk-log", RichLog)
        log.clear()
        self.say(f"Destination  {preview['root']}", f"bold {CYAN}")
        for op in preview["operations"]:
            self.say(Text.assemble((f"{op['kind'].upper():<8}", GOLD), op["path"], (f"  +{op['added']} -{op['removed']}", DIM)))
        for op in preview["operations"]:
            for line in op["diff"].splitlines():
                self.say(line, GREEN if line.startswith("+") else RED if line.startswith("-") else "")
        for check in preview.get("checks", []):
            self.say(Text.assemble((f"{check['status'].upper():<9}", GREEN if check["status"] == "passed" else GOLD), check["name"]))
        for item in preview["blockers"]:
            self.say("BLOCKED  " + item, f"bold {RED}")
        for note in preview.get("notes", []):
            self.say("NOTE  " + note, GOLD)
        write = self.query_one("#disk-write", Button)
        write.label = preview["confirmation"]
        write.disabled = not preview["eligible"]
        self.query_one("#disk-cancel", Button).focus()

    def action_close(self):
        self.dismiss()

    async def on_button_pressed(self, event: Button.Pressed):
        app, key = self.app, event.button.id
        if key == "disk-cancel":
            self.dismiss()
            return
        event.button.disabled = True
        try:
            if key == "disk-inspect":
                self.found = await asyncio.to_thread(self.space.inspect, self.query_one("#disk-path", Input).value)
                self.say(f"Folder  {self.found['root']}", f"bold {CYAN}")
                self.say(f"{self.found['files']} supported files. Linking reads only.", DIM)
                for item in self.found["skipped"][:12]:
                    self.say(f"skipped  {item['path']}  ({item['reason']})", DIM)
                link = self.query_one("#disk-link", Button)
                link.disabled = False
                link.label = f"Link {self.found['name']}"
            elif key == "disk-link" and self.found:
                status = await asyncio.to_thread(self.space.link, self.found["root"])
                app.project_id, app.run_id = status["project_id"], None
                self.found = None
                self.query_one("#disk-path", Input).value = ""
                link = self.query_one("#disk-link", Button)
                link.label, link.disabled = "Link this folder", True
                verb = "Already linked. Selected" if status.get("existing") else "Linked"
                self.say(f"{verb} {status.get('name') or status.get('root', '')} as project {status['project_id']}. "
                         "Press 1 to run an analysis, then preview it on disk.", GREEN)
            elif key == "disk-preview" and app.run_id:
                self.say("Verifying the exact candidate…", DIM)
                self.show(await asyncio.to_thread(self.space.preview, app.run_id))
            elif key == "disk-rollback-preview" and self.last:
                self.show(await asyncio.to_thread(self.space.rollback_preview, self.last))
            elif key == "disk-write" and self.preview:
                action = self.space.commit if self.preview["op"] == "write" else self.space.rollback
                tx = await asyncio.to_thread(action, self.preview["id"], self.preview["confirmation"])
                self.preview = None
                self.query_one("#disk-write", Button).label = "Save to folder"
                self.say(f"{tx['kind'].title()} {tx['status']}  ·  transaction {tx['id']}", f"bold {GREEN}")
                for op in tx["operations"]:
                    self.say(f"  {op['kind']:<8} {op['path']}")
            elif key == "disk-refresh":
                await asyncio.to_thread(self.space.refresh, app.project_id)
                self.say("Link refreshed from the folder.", GREEN)
            elif key == "disk-recover":
                report = await asyncio.to_thread(self.space.recover, app.project_id)
                self.say(f"Recovery: {report['status']['label']}", GREEN)
        except PROBLEMS as error:
            self.notify(explain(error), severity="error")
            self.say(explain(error), RED)
        finally:
            event.button.disabled = False
            self.paint_status()
            if not self.preview:
                self.query_one("#disk-write", Button).disabled = True
