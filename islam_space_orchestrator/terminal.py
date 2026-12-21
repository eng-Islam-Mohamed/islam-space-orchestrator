"""Terminal dashboard based on the provided space console reference."""

import asyncio
from datetime import datetime
import os
from pathlib import Path
import sys
import time
from time import monotonic
import webbrowser

from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.theme import Theme
from textual.widget import Widget
from textual.widgets import Button, Checkbox, Input, RichLog, Select, Static

from . import __version__
from .banner import BACKGROUND, astronaut, lettering
from .engine import WORKFLOWS, Engine
from .pipeline_display import PipelineReadout, readout as pipeline_readout, render as render_pipeline
from .sources import folder_files, repository_files
from .terminal_editor import CodeEditor
from .terminal_intro import LaunchScreen

CYAN, GOLD, GREEN, RED, DIM = "#78dff4", "#ffcd62", "#61efa1", "#ff777c", "#9cb2c1"
FRAME = "#5e8496"
ART_DIR = Path(__file__).parent
PIPELINE_TRANSITION = 0.45
PIPELINE_FRAME_INTERVAL = 0.10

QUICK_TOOLS = (
    ("architecture", "⌕ Analyze"), ("repair", "◈ Fix"), ("tests", "△ Test"),
    ("security", "◇ Secure"), ("performance", "⌁ Optimize"), ("review", "</> Review"),
    ("github", "↗ GitHub"),
)


def terminal_image_widget() -> type[Widget] | None:
    if not (sys.stdin and sys.stdout and sys.stdin.isatty() and sys.stdout.isatty()) or "NO_COLOR" in os.environ:
        return None
    from textual_image.renderable import Image as Renderable, SixelImage as Sixel, TGPImage as TGP
    from textual_image.widget import SixelImage, TGPImage

    if Renderable is Sixel or (sys.platform == "win32" and os.environ.get("WT_SESSION")):
        return SixelImage
    return TGPImage if Renderable is TGP else None
TONE = {"completed": GREEN, "running": GOLD, "failed": RED, "blocked": GOLD,
        "skipped": DIM, "pending": DIM, "cancelled": RED, "queued": CYAN}
LINEUP = [("review", "Auditor", "◉"), ("security", "Security", "◇"), ("architecture", "Architect", "≡"),
          ("repair", "Fixer", "⋇"), ("verify", "Tester", "△"), ("verdict", "Reviewer", "</>"),
          ("github", "GitHub", "↗")]
PIPELINE_LABELS = tuple((key, label) for key, label, _ in LINEUP)
MENU = [("1", "▶", "Run Analysis", "run"), ("2", "≡", "Agents", "agents"),
        ("7", "▧", "Code Studio", "code"), ("8", "⇄", "Disk", "disk"),
        ("3", "▣", "Repository", "repository"), ("4", "▤", "Reports", "reports"),
        ("5", "↺", "History", "history"), ("6", "⊙", "Settings", "settings"),
        ("0", "×", "Exit", "exit")]


def text(value="", style=""):
    return Text(value, style=style)


def panel(identifier: str, title: str):
    element = Vertical(id=identifier)
    element.border_title = title
    return element


def update_pipeline_image(widget, image) -> None:
    from textual_image.widget.sixel import Image as SixelImage, _ImageSixelImpl

    # The Sixel setter recomposes the renderer, briefly leaving a blank panel.
    # Pipeline frames share one canvas size, so repaint the mounted renderer.
    if isinstance(widget, SixelImage) and widget.image is not None and widget.children:
        renderer = widget.children[0]
        if isinstance(renderer, _ImageSixelImpl):
            widget._image = renderer.image = image
            renderer.refresh()
            return
    widget.image = image


class StageTile(Static):
    """Faceted stage readout with color and a text status mark."""

    def __init__(self, key: str, label: str, symbol: str):
        super().__init__("", id=f"step-{key}", classes="stage")
        self.stage_key = key
        self.label = label
        self.symbol = symbol
        self.phase = "pending"

    def display(self, phase: str) -> None:
        self.phase = phase
        self.refresh()

    def render(self) -> Text:
        width = max(6, self.size.width)
        status_mark = {"completed": "✓", "running": "◉", "failed": "×",
                       "blocked": "!", "cancelled": "×", "skipped": "–"}.get(self.phase, "○")
        status_color = TONE.get(self.phase, DIM)
        outline = {"running": GOLD, "blocked": GOLD, "failed": RED, "cancelled": RED,
                   "completed": GREEN if self.stage_key == "security" else CYAN}.get(self.phase, FRAME)
        prefix = "╱" + "─" * (width - 2) + "╲"
        suffix = "╲" + "─" * (width - 2) + "╱"
        label = self.label[:width - 2]
        symbol = self.symbol if self.size.height >= 5 else status_mark
        result = Text(no_wrap=True, overflow="crop")
        result.append(prefix + "\n", f"bold {outline}" if self.phase == "running" else outline)
        rows = [(symbol, outline), (label, "#edf5f8")]
        if self.size.height >= 5:
            rows.append((status_mark, status_color))
        surface = "#2e1d0b" if self.phase == "running" else "#0a151c"
        for value, tone in rows:
            result.append("│", outline)
            result.append(value.center(width - 2), f"{tone} on {surface}")
            result.append("│\n", outline)
        result.append(suffix, outline)
        return result


class AgentMesh(Static):
    """Live drawing of the agents and the messages between them. Redrawn from the run on each tick."""

    def __init__(self, **kwargs):
        super().__init__("", **kwargs)
        self.run = None

    def render(self) -> Text:
        from .mesh_art import render as draw
        return draw(self.run, self.size.width, self.size.height, time.time(), motion=self.app.motion)


class ConsoleDialog(ModalScreen):
    BINDINGS = [("escape", "dismiss_console", "Close")]

    def __init__(self, mode: str, workflow: str = "repair"):
        super().__init__()
        self.mode = mode
        self.workflow = workflow

    def compose(self) -> ComposeResult:
        app = self.app
        projects = [(item["name"], item["id"]) for item in app.engine.overview()["projects"]]
        with Vertical(id="dialog"):
            yield Static({"run": "RUN ANALYSIS", "repository": "PROJECT SOURCE", "history": "RUN HISTORY",
                          "settings": "SETTINGS"}[self.mode], classes="dialog-title")
            if self.mode in {"run", "repository"}:
                yield Select(projects, value=app.project_id or Select.NULL, prompt="Choose a project", id="project")
            if self.mode == "repository":
                yield Input(placeholder="Local file, folder, or HTTPS Git URL", id="path")
                yield Static("For ZIP, multiple files, and Code Studio, open the web workspace.", classes="dialog-note")
            elif self.mode == "run":
                yield Select([(name, key) for key, name in WORKFLOWS.items()]+[("Run All Agents","all"),("Custom Pipeline","custom")], value=self.workflow, allow_blank=False,
                             id="workflow")
                yield Input(placeholder="Goal (optional)", id="goal")
                yield Input(placeholder="Custom only: architecture,performance or plan.json", id="agents-list")
            elif self.mode == "history":
                options = [(f'{item["project_name"]} / {WORKFLOWS[item["workflow"]]} / {item["id"][:6]}',
                            item["id"]) for item in app.engine.overview()["runs"]]
                yield Select(options, value=app.run_id or Select.NULL, prompt="Choose a run", id="history")
            else:
                yield Checkbox("Use hosted AI (paid source batches)", value=app.use_model, id="model")
                yield Checkbox("Run tests in Docker when a runner is available", value=app.use_docker, id="docker")
                yield Static("Token required. All eligible source is sent in paid batches.", classes="dialog-note")
            with Horizontal(classes="dialog-actions"):
                yield Button({"run": "Start run", "repository": "Open project", "history": "Open run",
                              "settings": "Save"}[self.mode], variant="primary", id="confirm")
                yield Button("Web dashboard", id="web")
                yield Button("Close", id="close")

    def action_dismiss_console(self):
        self.dismiss()

    async def on_button_pressed(self, event: Button.Pressed):
        app = self.app
        if event.button.id == "close":
            self.dismiss()
            return
        if event.button.id == "web":
            app.action_browser()
            return
        try:
            if self.mode in {"run", "repository"}:
                selected = self.query_one("#project", Select).value
                location = self.query_one("#path", Input).value.strip() if self.mode == "repository" else ""
                if location:
                    remote = location.startswith("https://")
                    event.button.disabled = True
                    try:
                        title, files = await asyncio.to_thread(repository_files if remote else folder_files, location)
                        selected = app.engine.store.add_project(title, "repository" if remote else "local",
                                                                files, location)["id"]
                    finally:
                        event.button.disabled = False
                if not isinstance(selected, str):
                    self.notify("Choose a project or import a local path.", severity="warning")
                    return
                if self.mode == "run":
                    workflow = self.query_one("#workflow", Select).value
                    goal = self.query_one("#goal", Input).value.strip()
                    custom=self.query_one("#agents-list",Input).value.strip() if workflow=="custom" else ""
                    if workflow=="custom" and not custom:
                        raise ValueError("Enter agent names or a plan path.")
                    app.start_run(selected, "repair" if workflow in ("custom","all") else str(workflow), goal,custom)
                else:
                    app.project_id = selected
                    app.run_id = None
                    app.mode = "activity"
            elif self.mode == "history":
                active = self.query_one("#history", Select).value
                if not isinstance(active, str):
                    return
                app.run_id = active
                app.project_id = app.engine.store.run(active)["project_id"]
                app.mode = "activity"
            else:
                app.use_model = self.query_one("#model", Checkbox).value
                app.use_docker = self.query_one("#docker", Checkbox).value
        except (OSError, ValueError) as error:
            self.notify(str(error), severity="error")
            return
        self.dismiss()


class Terminal(App):
    TITLE = "Islam Space Orchestrator"
    BINDINGS = [
        ("1", "section('run')", "Run"), ("2", "section('agents')", "Agents"),
        ("3", "section('repository')", "Repository"), ("4", "section('reports')", "Reports"),
        ("5", "section('history')", "History"), ("6", "section('settings')", "Settings"),
        ("7", "section('code')", "Code Studio"), ("8", "section('disk')", "Disk"),
        ("0,q", "section('exit')", "Exit"), ("b", "browser", "Open dashboard"),
        ("d", "diff", "View diff"), ("m", "toggle_mesh", "Agent mesh"), ("escape", "cancel_run", "Cancel run"),
    ]
    CSS_PATH = "terminal.tcss"

    def __init__(self, engine: Engine, url: str, project_id: str | None = None,
                 *, image_widget: type[Widget] | None = None, motion: bool = True):
        super().__init__()
        self.register_theme(Theme("orbit", primary=CYAN, accent=GOLD, background=BACKGROUND,
                                  surface="#0a141d", panel="#192e39", foreground="#eaf3f6",
                                  warning=GOLD, error=RED, success=GREEN))
        self.theme = "orbit"
        self.engine = engine
        self.image_widget = image_widget
        if not motion:
            self.animation_level = "none"
        self.motion = self.animation_level != "none"
        self.code_draft = ("snippet.py", "", "repair")
        self.url = url
        self.project_id = project_id
        self.run_id: str | None = None
        self.mode = "activity"
        self.use_model = False
        self.use_docker = False
        self.state_key = None
        self.layout_size = None
        self.pipeline_key: PipelineReadout | None = None
        self.pipeline_image_failed = False
        self.pipeline_run_id: str | None = None
        self.pipeline_frame = None
        self.progress_from = 0.0
        self.progress_started = 0.0
        self.mesh_choice: bool | None = None  # None: show the mesh while a run is active.

    def artwork(self, identifier: str, filename: str, fallback) -> Widget:
        if self.image_widget is None:
            return Static(fallback(), id=identifier)
        return self.image_widget(ART_DIR / filename, id=identifier,
                                 on_error=lambda _: Static(fallback(), classes="art-fallback"))

    def pipeline_error(self, _error: Exception) -> Widget:
        self.pipeline_image_failed = True
        self.screen.remove_class("graphic-pipeline")
        return Static("")

    def compose(self) -> ComposeResult:
        yield Static(Text.assemble(("[ ", DIM), ("islam@dev ", GREEN), ("~/workspace ", CYAN),
                                   ("» Islam space orchestrator", GOLD), (" ]", DIM)), id="command")
        with Horizontal(id="hero"):
            yield self.artwork("art", "terminal-astronaut.png", astronaut)
            with Vertical(id="hero-copy"):
                yield self.artwork("lettering", "terminal-wordmark.png", lettering)
                yield Static("ISLAM SPACE  /  ORCHESTRATOR", id="hero-small")
                yield Static("A I   M U L T I - A G E N T   S O F T W A R E   E N G I N E E R I N G   P L A T F O R M", id="tagline")
                with Horizontal(id="quick-tools"):
                    for key, title in QUICK_TOOLS:
                        yield Button(title, id=f"tool-{key}")
            capabilities = Static(Text("\n").join(Text.assemble((f"{item:<19}", ""), (" ✓", GREEN))
                                  for item in ("Multi-Agent", "Self-Healing", "Multi-Language",
                                               "Repository import", "Token access")), id="capabilities")
            capabilities.border_title = f"v{__version__}"
            yield capabilities
        with Horizontal(id="body"):
            with panel("menu", ">_ Menu"):
                for key, symbol, label, command in MENU:
                    identifier = "exit" if command == "exit" else f"menu-{command}"
                    if command == "exit":
                        yield Static("─" * 18, id="menu-divider")
                    caption = Text.assemble((symbol, GOLD if command == "run" else CYAN),
                                            f" {label:<11}", (f" [{key}]", DIM))
                    if command == "run":
                        caption = Text("▶ Run Analysis [1]", style=f"bold {GOLD}")
                    button = Button(caption, id=identifier, classes="current" if command == "run" else "")
                    button.styles.line_pad = 0
                    yield button
            with Vertical(id="work"):
                if self.image_widget is not None:
                    yield self.image_widget(id="pipeline-art", on_error=self.pipeline_error)
                with panel("pipeline", "◇ Pipeline Execution"):
                    yield Static("", id="pipeline-title")
                    with Horizontal(id="stages"):
                        for index, (key, title, symbol) in enumerate(LINEUP):
                            if index:
                                yield Static("→", classes="arrow")
                            yield StageTile(key, title, symbol)
                    yield Static("", id="progress")
                with Horizontal(id="evidence"):
                    with panel("log-panel", "▤ Live Logs"):
                        yield RichLog(id="stream", wrap=True, markup=False, highlight=False)
                    with panel("mesh-panel", "◈ Agent Mesh  [M]"):
                        yield AgentMesh(id="mesh")
                    with panel("summary-panel", "≡ Project Summary"):
                        yield Static("", id="summary")
        yield Static("", id="verdict")

    def on_mount(self):
        self.screen.set_class(self.motion, "with-motion")
        self.resize_layout(self.size.width, self.size.height)
        self.refresh_state()
        self.set_interval(0.35, self.refresh_state)
        self.query_one("#menu-run", Button).focus()
        if self.motion:
            self.set_interval(PIPELINE_FRAME_INTERVAL, self.paint_pipeline)
            self.set_interval(0.1, self.tick_mesh)
            self.push_screen(LaunchScreen(), lambda _: self.refresh_state())

    def on_resize(self, event):
        self.resize_layout(event.size.width, event.size.height)

    def resize_layout(self, width, height):
        if not self.screen_stack or isinstance(self.screen, ModalScreen):
            return
        self.layout_size = (width, height)
        self.screen.set_class(width < 113, "compact")
        self.screen.set_class(width < 91, "narrow")
        self.screen.set_class(0 < height < 30, "short")
        self.screen.set_class(
            self.image_widget is not None and not self.pipeline_image_failed and width >= 82 and height >= 22,
            "graphic-pipeline",
        )
        self.screen.set_class(width < 140 or height < 38, "compact-pipeline")
        self.screen.set_class(height <= 30, "low-pipeline")
        run_label = "▶ Run Analysis [1]" if width >= 132 else "▶ Run Analysis"
        self.query_one("#menu-run", Button).label = Text(run_label, style=f"bold {GOLD}")
        compact_labels = ("Analyze", "Fix", "Test", "Secure", "Perf", "Review", "GitHub")
        for index, (key, label) in enumerate(QUICK_TOOLS):
            control = self.query_one(f"#tool-{key}", Button)
            control.styles.line_pad = 0
            control.label = label if width >= 145 else compact_labels[index]
        if self.image_widget is None and width >= 113 and height >= 30:
            self.query_one("#lettering", Static).update(lettering(width - width * 21 // 100 - 33))

    def action_section(self, section: str):
        if isinstance(self.screen, ModalScreen):
            return
        if section == "exit":
            self.exit()
            return
        for _, _, _, key in MENU:
            if key != "exit":
                button = self.query_one(f"#menu-{key}", Button)
                button.set_class(section == key, "current")
                if section == key and button.visible:
                    button.focus()
        if section in {"agents", "reports"}:
            self.mode = "agents" if section == "agents" else "reports"
            self.refresh_state()
        elif section == "code":
            self.push_screen(CodeEditor(), lambda _: self.refresh_state())
        elif section == "disk":
            from .terminal_disk import DiskDialog
            self.push_screen(DiskDialog(), lambda _: self.refresh_state())
        else:
            self.push_screen(ConsoleDialog(section), lambda _: self.refresh_state())

    def on_button_pressed(self, event: Button.Pressed):
        identifier = event.button.id or ""
        if identifier == "exit" or identifier.startswith("menu-"):
            self.action_section(identifier.removeprefix("menu-"))
        elif identifier.startswith("tool-"):
            workflow = identifier.removeprefix("tool-")
            if workflow == "github":
                self.action_section("repository")
            else:
                self.push_screen(ConsoleDialog("run", workflow), lambda _: self.refresh_state())

    def action_toggle_mesh(self):
        if isinstance(self.screen, ModalScreen):
            return
        self.mesh_choice = not self.screen.has_class("meshing")
        self.state_key = None
        self.refresh_state()

    def tick_mesh(self):
        if self.screen_stack and not isinstance(self.screen, ModalScreen) and self.screen.has_class("meshing"):
            self.query_one("#mesh", AgentMesh).refresh()

    def action_browser(self):
        webbrowser.open(f"{self.url}/?run={self.run_id}" if self.run_id else self.url)

    def action_diff(self):
        self.mode = "diff"
        self.refresh_state()

    def action_cancel_run(self):
        if self.run_id and not isinstance(self.screen, ModalScreen):
            try:
                self.engine.cancel(self.run_id)
                self.notify("Cancellation requested.")
            except ValueError:
                self.notify("This run is already finished.")

    def start_run(self, project_id: str, workflow: str, goal: str = "",custom="") -> None:
        from .plans import compile_plan
        import json
        from pathlib import Path
        raw=None
        if custom.endswith(".json"):
            try:
                raw=json.loads(Path(custom).read_text(encoding="utf-8-sig"))
            except OSError as exc:
                raise ValueError("Could not read plan") from exc
            if not isinstance(raw,dict):
                raise ValueError("Invalid plan")
            custom=""
        plan=compile_plan(workflow,custom,raw,self.use_model)
        run = self.engine.start(project_id, workflow, goal, self.use_model, self.use_docker,plan=plan)
        self.project_id = project_id
        self.run_id = run["id"]
        self.mode = "activity"

    @staticmethod
    def stages(run):
        result = dict(run["stages"]) if run else {}
        if run and run["status"] == "completed":
            result["verdict"] = "completed"
        elif run and run["status"] in {"needs_review", "failed"}:
            result["verdict"] = "blocked"
        if run and "judge" in run.get("nodes", {}):
            result["verdict"] = run["nodes"]["judge"]
        result["github"] = "skipped" if run and run["finished"] else "pending"
        return result

    def refresh_state(self):
        from .store import state_directory
        if self.engine.local_root and self.engine.local_root!=state_directory():
            self.exit()
            return
        if not self.screen_stack or isinstance(self.screen, ModalScreen):
            return
        if not self.screen.query("#progress"):
            return
        if self.layout_size != (self.size.width, self.size.height):
            self.resize_layout(self.size.width, self.size.height)
        run = self.engine.store.run(self.run_id) if self.run_id else None
        steps = self.stages(run)
        pipeline = pipeline_readout(run, tuple(steps.get(key, "pending") for key, _, _ in LINEUP))
        if self.pipeline_run_id != self.run_id or (self.pipeline_key and pipeline.percent != self.pipeline_key.percent):
            now = monotonic()
            self.progress_from = self.progress_fill(now) if self.pipeline_run_id == self.run_id else 0.0
            self.progress_started = now
        self.pipeline_key = pipeline
        self.pipeline_run_id = self.run_id
        self.paint_pipeline()
        mesh = self.query_one("#mesh", AgentMesh)
        mesh.run = run
        visible = self.mesh_choice if self.mesh_choice is not None else bool(run and not run["finished"])
        self.screen.set_class(visible, "meshing")
        if not self.motion:
            mesh.refresh()
        signature = (self.run_id, self.project_id, self.mode, self.size.width, self.size.height < 30,
                     self.query_one("#progress", Static).size.width, self.query_one("#pipeline-title", Static).size.width,
                     len(run["events"]) if run else 0,
                     run["status"] if run else "idle", bool(run and run["finished"]))
        if signature == self.state_key:
            return
        self.state_key = signature
        status = run["status"] if run else "ready"
        color = GREEN if status == "completed" else GOLD if status in {"needs_review", "failed", "cancelled"} else CYAN
        name = WORKFLOWS[run["workflow"]] if run else "Choose a workflow"
        title = self.query_one("#pipeline-title", Static)
        tag = "[ " + status.replace("_", " ").upper() + " ]"
        title.update(Text.assemble((name, DIM),
                                   (" " * max(1, title.size.width - len(name) - len(tag)), ""),
                                   (tag, f"bold {color}")))
        for key, _, _ in LINEUP:
            self.query_one(f"#step-{key}", StageTile).display(steps.get(key, "pending"))
        self.show_evidence(run, steps)
        metrics = run["metrics"] if run else {}
        elapsed = metrics.get("elapsed_ms", 0) / 1000
        finish = {"completed": "Orchestration completed successfully", "needs_review": "Verification needs review",
                  "failed": "Run failed", "cancelled": "Run cancelled", "running": "Orchestration running",
                  "queued": "Run queued"}.get(status, "Ready")
        banner = self.query_one("#verdict", Static)
        banner.set_class(status in {"needs_review", "failed", "cancelled"}, "attention")
        banner.set_class(status in {"ready", "running", "queued"}, "active")
        banner.update(Text.assemble((f"✓  {finish}" if status == "completed" else f"●  {finish}", f"bold {color}"),
                                   ("  │  ", DIM), ("[B] Web dashboard   [D] Changes   [M] Agent mesh", CYAN),
                                   ("   │   ", DIM), (f"Total time: {elapsed:.2f}s", CYAN)))

    def progress_fill(self, now: float) -> float:
        target = self.pipeline_key.percent if self.pipeline_key else 0
        if not self.motion:
            return target
        remaining = max(0, 1 - (now - self.progress_started) / PIPELINE_TRANSITION)
        return target + (self.progress_from - target) * remaining ** 3

    def paint_pipeline(self) -> None:
        pipeline = self.pipeline_key
        if pipeline is None or not self.screen_stack or isinstance(self.screen, ModalScreen) or not self.screen.query("#progress"):
            return
        now = monotonic()
        fill = round(self.progress_fill(now), 1)
        stripe = int(now * 36) % 24 if self.motion and pipeline.status == "running" else 0
        graphical = self.screen.has_class("graphic-pipeline")
        output = self.query_one("#progress", Static)
        length = max(12, min(44, output.size.width - 48))
        frame = (pipeline, fill, stripe, graphical, length)
        if frame == self.pipeline_frame:
            return
        self.pipeline_frame = frame
        if graphical:
            artwork = self.query_one("#pipeline-art")
            frame_image = render_pipeline(PIPELINE_LABELS, pipeline, fill=fill, stripe_offset=stripe)
            update_pipeline_image(artwork, frame_image)
            return

        progress = Text(no_wrap=True, overflow="crop")
        progress.append(pipeline.message + "\n", DIM)
        filled = round(length * fill / 100)
        for index in range(filled):
            shading = (index + stripe // 4) % 6 < 2
            progress.append("▓" if shading else "█", "#c57e13" if shading else GOLD)
        progress.append("─" * (length - filled), FRAME)
        color = TONE.get(pipeline.status, CYAN)
        progress.append(f"  {pipeline.percent:>3}%   ", f"bold {color}")
        progress.append(f"│  Files  {pipeline.files}   │  Changes  ", CYAN)
        progress.append(f"+{pipeline.added}", GREEN)
        progress.append(f" / −{pipeline.removed}", RED)
        output.update(progress)

    def show_evidence(self, run, steps):
        stream = self.query_one("#stream", RichLog)
        stream.clear()
        log = self.query_one("#log-panel", Vertical)
        log.border_title = {"activity": "▤ Live Logs", "agents": "≡ Agent activity", "reports": "▤ Review report",
                            "diff": "▤ Proposed changes"}[self.mode]
        project = self.engine.store.project(self.project_id) if self.project_id else None
        metrics = run["metrics"] if run else {}
        checks = run["checks"]["after"] if run else []
        measured = [item for item in checks if item["status"] in {"passed", "failed"}]
        fields = [
            ("Repository", (project or {}).get("name", "No project")),
            ("Languages", ", ".join(metrics.get("languages", [])) or "Pending"),
            ("Files", str(len(project["files"])) if project else "0"),
            ("Lines", str(sum(len(source.splitlines()) for source in project["files"].values())) if project else "0"),
            ("Findings", str(len(run["findings"])) if run else "0"),
            ("Proposals", str(len(run["changes"])) if run else "0"),
            ("Checks", f'{metrics.get("passed", 0)} / {len(measured)}' if measured else "Pending"),
            ("Mode", "Hosted AI" if (run or {}).get("model") == "hosted" else "Local"),
        ]
        summary = Text()
        for label, item in fields:
            summary.append(f"{label:<11} : ", DIM)
            summary.append(item + "\n", CYAN)
        self.query_one("#summary", Static).update(summary)
        if not run:
            stream.write("Choose Run Analysis [1] to start.")
            return
        if self.mode == "agents":
            for key, label, _ in LINEUP:
                state = steps.get(key, "pending")
                stream.write(Text.assemble((f"{label:<13}", CYAN), (state.upper(), TONE.get(state, DIM))))
        elif self.mode == "reports":
            if run.get("quality"):
                gate = run["quality"]
                if gate["after"] is None:
                    stream.write(Text("Gate HOLD - " + gate["reasons"][0], GOLD))
                else:
                    stream.write(Text(f"Quality {gate['after']}/100   Gate {'PASS' if gate['passed'] else 'HOLD'}", CYAN))
            if "ai_cost" in run:
                stream.write(Text(f"Hosted AI  {run['model_calls']} calls  USD {run['ai_cost']:.8f}", CYAN))
                for stage, stats in run.get("coverage", {}).items():
                    reviewed = f"{stats['reviewed']} of " if stats.get("skipped") else ""
                    stream.write(Text(f"{stage}: {reviewed}{stats['eligible']} eligible files | {stats['completed']}/{stats['batches']} batches", CYAN))
                for stage, note in run["ai_notes"].items():
                    stream.write(Text.assemble((stage.title() + "  ", GOLD), note))
            for finding in run["findings"]:
                stream.write(Text.assemble((finding["severity"].upper().ljust(9), GOLD),
                                           (f'{finding["path"]}:{finding["line"]}   ', CYAN), finding["title"]))
            for check in checks:
                stream.write(Text.assemble((check["status"].upper().ljust(9), TONE.get(check["status"], GREEN)),
                                           check["name"], ("   " + check["output"].splitlines()[0] if check["output"] else "", DIM)))
            if not run["findings"] and not checks:
                stream.write("Evidence is pending.")
        elif self.mode == "diff":
            for change in run["changes"]:
                for line in change["diff"].splitlines():
                    stream.write(text(line, GREEN if line.startswith("+") else RED if line.startswith("-") else ""))
            if not run["changes"]:
                stream.write("This run has no proposed changes.")
        else:
            codes = {"intake": "INFO", "review": "AUDIT", "security": "SECURITY", "architecture": "ARCH",
                     "performance": "PERF", "repair": "FIXER", "verify": "TEST"}
            tones = {"intake": CYAN, "review": CYAN, "security": RED, "architecture": "#c5a3ff",
                     "performance": CYAN, "repair": GOLD, "verify": GREEN}
            for event in run["events"]:
                stamp = datetime.fromisoformat(event["at"]).astimezone().strftime("%H:%M:%S")
                tag = codes.get(event["stage"], "RUN")
                stream.write(Text.assemble((f"[{stamp}]  ", DIM),
                                           (f" {tag:<8}", f"bold {tones.get(event['stage'], CYAN)} on #172832"),
                                           "  ", event["message"]))

