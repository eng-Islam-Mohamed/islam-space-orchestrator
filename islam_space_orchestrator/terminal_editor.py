"""Edit a snippet and submit it to the same pipeline as imported projects."""

from pathlib import PurePosixPath

from rich.text import Text
from textual import on
from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Input, Label, Select, Static, TextArea

from .engine import WORKFLOWS
from .messages import PROBLEMS, explain
from .sources import checked_files, language


class CodeEditor(ModalScreen):
    BINDINGS = [
        Binding("f5,ctrl+enter", "run_code", "Run code", priority=True),
        Binding("escape", "close_editor", "Close", priority=True),
    ]

    def compose(self) -> ComposeResult:
        filename, source, workflow = self.app.code_draft
        with Vertical(id="code-dialog"):
            yield Label("Code Studio", classes="dialog-title")
            with Horizontal(id="code-controls"):
                with Vertical(classes="code-field"):
                    yield Label("Filename", id="code-filename-label")
                    yield Input(filename, placeholder="snippet.py", id="code-filename")
                with Vertical(classes="code-field"):
                    yield Label("Workflow", id="code-workflow-label")
                    yield Select([(title, key) for key, title in WORKFLOWS.items()],
                                 value=workflow, allow_blank=False, id="code-workflow")
            editor = TextArea(source, id="code-source", show_line_numbers=True, soft_wrap=False,
                              placeholder="Type or paste your source code here")
            editor.indent_width = 4
            yield editor
            yield Static("", id="code-error", markup=False)
            with Horizontal(classes="dialog-actions"):
                yield Button("Run code", id="run-code", variant="primary")
                yield Button("Close", id="close-code")
            yield Static("F5 Run   ·   Esc Close", id="code-shortcuts")

    def on_mount(self) -> None:
        self.query_one("#code-source", TextArea).focus()
        if self.app.motion:
            dialog = self.query_one("#code-dialog")
            dialog.styles.opacity = 0.35
            dialog.styles.animate("opacity", value=1.0, duration=0.18, easing="out_cubic")

    def save_draft(self) -> tuple[str, str, str]:
        filename = self.query_one("#code-filename", Input).value
        source = self.query_one("#code-source", TextArea).text
        workflow = str(self.query_one("#code-workflow", Select).value)
        self.app.code_draft = (filename, source, workflow)
        return self.app.code_draft

    @on(Button.Pressed, "#close-code")
    def action_close_editor(self) -> None:
        self.save_draft()
        self.dismiss()

    @on(Button.Pressed, "#run-code")
    def action_run_code(self) -> None:
        filename, source, workflow = self.save_draft()
        path = filename.strip()
        if not language(path):
            self.show_error("Use a supported filename extension such as .py, .c, .java, .js, or .ts.", "#code-filename")
            return
        if not source.strip():
            self.show_error("Enter some source code to run the pipeline.", "#code-source")
            return

        try:
            files = checked_files({path: source})
            name = PurePosixPath(next(iter(files))).name
            project = self.app.engine.store.add_project(name, "editor", files)
            self.app.start_run(project["id"], workflow)
        except PROBLEMS as error:
            self.show_error(explain(error), "#code-source")
            return
        self.dismiss()

    def show_error(self, message: str, field: str) -> None:
        self.query_one("#code-error", Static).update(Text(message))
        self.query_one(field).focus()
