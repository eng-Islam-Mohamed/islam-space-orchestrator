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
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.theme import Theme
from textual.widget import Widget
from textual.widgets import Button, Checkbox, Input, RichLog, Select, Static

from . import __version__, account, updates
from .banner import BACKGROUND, astronaut, lettering
from .engine import WORKFLOWS, Engine
from .messages import PROBLEMS, explain as plain
from .pipeline_display import PipelineReadout, fit, readout as pipeline_readout, render as render_pipeline, width_for
from .quality import attention, count, doubt, explain, outcomes, partial, savable, unfixed, unread, untried
from .terminal_editor import CodeEditor
from .terminal_home import NOTICE, Dialog, HomePanel, SignInDialog, Tick, open_location
from .terminal_intro import LaunchScreen
from .workspace import Workspace

CYAN, GOLD, GREEN, RED, DIM = "#78dff4", "#ffcd62", "#61efa1", "#ff777c", "#9cb2c1"
FRAME = "#5e8496"
ART_DIR = Path(__file__).parent
PIPELINE_TRANSITION = 0.45
PIPELINE_FRAME_INTERVAL = 0.10

QUICK_TOOLS = (
    ("repair", "◈ Fix all"), ("review", "</> Review"), ("security", "◇ Security"),
    ("performance", "⌁ Speed"), ("tests", "△ Tests"), ("architecture", "≡ Structure"),
)
ART_RATIO, WORDMARK_RATIO = 267 / 132, 743 / 61


def terminal_image_widget() -> type[Widget] | None:
    if not (sys.stdin and sys.stdout and sys.stdin.isatty() and sys.stdout.isatty()) or "NO_COLOR" in os.environ:
        return None
    try:
        from textual_image.renderable import Image as Renderable, SixelImage as Sixel, TGPImage as TGP
        from textual_image.widget import SixelImage, TGPImage

        # Draw once. Windows can refuse to load any part of the picture library (Smart App Control).
        render_pipeline(PIPELINE_LABELS, pipeline_readout(None, ("pending",) * len(PIPELINE_LABELS)))
    except (ImportError, OSError):
        return None

    if Renderable is Sixel or (sys.platform == "win32" and os.environ.get("WT_SESSION")):
        return SixelImage
    return TGPImage if Renderable is TGP else None
TONE = {"completed": GREEN, "running": GOLD, "failed": RED, "blocked": GOLD,
        "skipped": DIM, "pending": DIM, "cancelled": RED, "queued": CYAN}
LINEUP = [("review", "Auditor", "◉"), ("security", "Security", "◇"), ("architecture", "Architect", "≡"),
          ("repair", "Fixer", "⋇"), ("verify", "Tester", "△"), ("verdict", "Reviewer", "</>")]
PIPELINE_LABELS = tuple((key, label) for key, label, _ in LINEUP)
# In the order people use them. Numbers stay stable across versions.
MENU = [("1", "▶", "Start analysis", "run"), ("3", "▣", "Open project", "repository"),
        ("4", "▤", "Results", "reports"), ("8", "⇄", "Save to folder", "disk"),
        ("5", "↺", "Past runs", "history"), ("7", "▧", "Write code", "code"),
        ("2", "≡", "Agents", "agents"), ("6", "⊙", "Settings", "settings"),
        ("0", "×", "Exit", "exit")]
KEYBAR = (("1", "Start"), ("3", "Open"), ("4", "Results"), ("8", "Save"), ("5", "Past runs"), ("6", "Settings"), ("0", "Exit"))


def cell_size() -> tuple[int, int]:
    """Pixels per terminal cell, needed to keep pictures in proportion."""
    try:
        from textual_image.widget import sixel
        size = sixel.get_cell_size()
        return (size.width, size.height) if size.width and size.height else (10, 20)
    except Exception:  # The terminal did not answer. Cells are about twice as tall as wide.
        return 10, 20


def when(value: str) -> str:
    return datetime.fromisoformat(value).astimezone().strftime("%d %b %H:%M")


def text(value="", style=""):
    return Text(value, style=style)


def panel(identifier: str, title: str):
    element = Vertical(id=identifier)
    element.border_title = title
    return element


def update_pipeline_image(widget, image) -> None:
    from textual_image.widget.sixel import Image as SixelImage, _ImageSixelImpl

    # The Sixel setter recomposes the renderer, briefly leaving a blank panel.
    # Frames share one canvas size until the window changes, so repaint the mounted renderer.
    if (isinstance(widget, SixelImage) and widget.image is not None and widget.children
            and getattr(widget.image, "size", None) == image.size):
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
        if self.size.height == 1:
            return Text(f"{status_mark} {self.label}"[:width - 1], f"bold {outline}" if self.phase == "running" else status_color,
                        no_wrap=True)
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


class ConsoleDialog(Dialog):
    """Start an analysis, open a project, reopen a past run, or change settings."""

    TITLES = {"run": "START ANALYSIS", "repository": "OPEN PROJECT", "history": "PAST RUNS", "settings": "SETTINGS"}
    CONFIRM = {"run": "Start analysis", "repository": "Open project", "history": "Open", "settings": "Save"}

    def __init__(self, mode: str, workflow: str = "repair"):
        super().__init__()
        self.mode = mode
        self.workflow = workflow
        self.docker_touched = False
        self.noticed = False

    def compose(self) -> ComposeResult:
        app, small = self.app, self.small
        with Vertical(id="dialog"):
            yield Static(self.TITLES[self.mode], classes="dialog-title")
            with VerticalScroll(id="dialog-body"):
                if self.mode in {"run", "repository"}:
                    projects = [(item["name"] + (" (sample)" if item["source"] == "example" else ""), item["id"])
                                for item in app.engine.overview()["projects"]]
                    yield Static("Project", classes="field-label")
                    yield Select(projects, value=app.project_id or Select.NULL, prompt="Choose a project",
                                 id="project", compact=small)
                    yield Input(placeholder="Or paste a folder path, ZIP or Git link, e.g. D:\\Projects\\shop",
                                id="path", compact=small)
                if self.mode == "repository":
                    yield Static("Opening a folder only reads it. Fixes are saved later, and only when you confirm.",
                                 classes="dialog-note")
                elif self.mode == "run":
                    yield Static("What should it do?", classes="field-label")
                    yield Select([(name + (" (all agents)" if key == "repair" else ""), key)
                                  for key, name in WORKFLOWS.items()] + [("Choose the agents myself", "custom")],
                                 value=self.workflow, allow_blank=False, id="workflow", compact=small)
                    yield Input(placeholder="architecture,performance or a plan.json path", id="agents-list", compact=small)
                    yield Input(placeholder="Anything specific? e.g. fix the checkout total (optional)", id="goal",
                                compact=small)
                elif self.mode == "history":
                    options = [(f'{item["project_name"]} · {WORKFLOWS[item["workflow"]]} · '
                                f'{item["status"].replace("_", " ")} · {when(item["created"])}', item["id"])
                               for item in app.engine.overview()["runs"]]
                    yield Select(options, value=app.run_id or Select.NULL, prompt="Choose a run", id="history", compact=small)
                if self.mode in {"run", "settings"}:
                    yield Tick("AI agents", value=app.account["ai"], id="model", disabled=not app.account["signed_in"])
                    yield Static("", id="model-note", classes="tick-note")
                    yield Tick("Run the project's own tests", value=bool(app.account["docker_choice"]), id="docker")
                    yield Static("Runs in an isolated Docker sandbox when it is available.", id="docker-note",
                                 classes="tick-note")
                if self.mode == "settings" and app.engine.local_root:
                    yield Tick("Tell me about new versions", value=app.account["updates"], id="updates")
                    yield Static("Once a day, the app reads the newest version number from pypi.org. It sends nothing "
                                 "about you or your code, and it never updates by itself.", classes="tick-note")
            with Horizontal(classes="dialog-actions"):
                yield Button(self.CONFIRM[self.mode], variant="primary", id="confirm")
                if self.mode in {"run", "settings"} and app.engine.local_root:
                    if not app.account["signed_in"]:
                        yield Button("Sign in for AI", id="sign-in")
                    elif self.mode == "settings" or app.usage.get("sign_in"):
                        yield Button("Use another token", id="sign-in")
                    if self.mode == "settings" and app.account["signed_in"]:
                        yield Button("Sign out", id="sign-out")
                yield Button("Cancel", id="close")

    def on_mount(self):
        super().on_mount()
        if self.mode in {"run", "settings"}:
            self.explain_ai()
            self.run_worker(self.look_again(), exclusive=True, group="account")
        if self.mode == "run":
            self.query_one("#agents-list", Input).display = self.workflow == "custom"
            self.check_tests()
        first = "#confirm" if self.mode != "repository" and (self.mode != "run" or self.app.project_id) else "#path"
        self.query_one(first).focus()

    async def look_again(self):
        """The account can be blocked or run out while the app is open, so ask at the moment it matters."""
        await self.app.load_usage()
        if self.is_mounted and not self.noticed:
            self.explain_ai()

    def explain_ai(self, notice: bool = False):
        state, on = self.app.account, self.query_one("#model", Tick).value
        if notice:
            words, tone = NOTICE, GOLD
        elif not state["signed_in"]:
            words, tone = "OFF. Sign in to turn AI on. The free local check still runs.", GOLD
        elif on and self.app.usage.get("error"):
            words, tone = self.app.usage["error"] + " The free local check runs instead.", RED
        elif on:
            words, tone = "ON. AI agents review and fix the code, using your daily budget.", GREEN
        else:
            words, tone = "OFF. Only the free local check runs.", GOLD
        self.query_one("#model-note", Static).update(Text(words, tone))

    def check_tests(self):
        """Turn tests on by themselves when this project's tests can really run here."""
        selected = self.query_one("#project", Select).value
        if isinstance(selected, str):
            self.run_worker(self.inspect_tests(selected), exclusive=True, group="tests")

    async def inspect_tests(self, project_id: str):
        from .runners import tests_ready
        files = self.app.engine.store.project(project_id)["files"]
        ready, detail = await asyncio.to_thread(tests_ready, files, project_id)
        tick = self.query_one("#docker", Tick)
        if self.app.account["docker_choice"] is None and not self.docker_touched:
            with self.prevent(Checkbox.Changed):
                tick.value = ready
        self.query_one("#docker-note", Static).update(Text(detail, GREEN if ready else DIM))

    def on_checkbox_changed(self, event: Checkbox.Changed):
        if event.checkbox.id == "model":
            self.noticed = False
            self.query_one("#confirm", Button).label = self.CONFIRM[self.mode]
            self.explain_ai()
        elif event.checkbox.id == "docker":
            self.docker_touched = True

    def on_select_changed(self, event: Select.Changed):
        if self.mode != "run" or not self.is_mounted:
            return
        if event.select.id == "workflow":
            self.query_one("#agents-list", Input).display = event.value == "custom"
        elif event.select.id == "project":
            self.check_tests()

    async def on_input_submitted(self, event: Input.Submitted):
        await self.confirm()

    async def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "close":
            self.dismiss(None)
        elif event.button.id == "sign-in":
            self.dismiss("sign-in")
        elif event.button.id == "sign-out":
            await self.sign_out(event.button)
        else:
            await self.confirm()

    async def sign_out(self, button: Button):
        app = self.app
        button.disabled = True
        try:
            left = await asyncio.to_thread(account.sign_out, app.engine)
        except PROBLEMS as error:
            self.notify(plain(error), severity="error")
            button.disabled = False
            return
        app.usage, app.project_id, app.run_id, app.mode = {}, app.engine.recent_project(), None, "activity"
        app.load_account()
        app.notify("Signed out. The free local check still works." + (" " + left if left else ""), timeout=10)
        self.dismiss(None)

    async def confirm(self):
        app, button = self.app, self.query_one("#confirm", Button)
        if button.disabled:
            return
        button.disabled = True
        try:
            if self.mode in {"run", "repository"}:
                selected = self.query_one("#project", Select).value
                location = self.query_one("#path", Input).value.strip()
                if location:
                    selected, note = await asyncio.to_thread(open_location, app.engine, location)
                    app.notify(note)
                if not isinstance(selected, str):
                    self.notify("Choose a project, or paste the path of its folder.", severity="warning")
                    return
                if self.mode == "repository" or location:
                    app.project_id, app.run_id, app.mode = selected, None, "activity"
            if self.mode == "run":
                workflow = self.query_one("#workflow", Select).value
                custom = self.query_one("#agents-list", Input).value.strip() if workflow == "custom" else ""
                if workflow == "custom" and not custom:
                    raise ValueError("Type the agents to use, or the path of a plan.")
                model, tests = self.query_one("#model", Tick).value, self.query_one("#docker", Tick).value
                if model and not app.account["notice"] and not self.noticed:
                    self.noticed = True
                    self.explain_ai(notice=True)
                    button.label = "I agree, start"
                    return
                self.save_choices()
                app.start_run(selected, "repair" if workflow == "custom" else str(workflow),
                              self.query_one("#goal", Input).value.strip(), custom, model=model, tests=tests)
            elif self.mode == "history":
                active = self.query_one("#history", Select).value
                if not isinstance(active, str):
                    return
                app.run_id = active
                app.project_id = app.engine.store.run(active)["project_id"]
                app.mode = "activity"
            elif self.mode == "settings":
                self.save_choices()
        except PROBLEMS as error:
            self.notify(plain(error), severity="error")
            return
        finally:
            button.disabled = False
            button.focus()  # A disabled button loses focus, and Enter must not land on Cancel.
        self.dismiss(None)

    def save_choices(self):
        """Keep what the user changed. Untouched switches stay automatic."""
        app, changed = self.app, {}
        model = self.query_one("#model", Tick).value
        if app.account["signed_in"] and model != app.account["ai"]:
            changed["ai"] = model
        if self.docker_touched:
            changed["docker"] = self.query_one("#docker", Tick).value
        if self.noticed:
            changed["notice"] = True
        if changed:
            account.remember(app.engine, **changed)
        for tick in self.query("#updates").results(Tick):
            if tick.value != app.account["updates"]:
                updates.choose(tick.value)
                app.refresh_news()
        app.load_account()


class Terminal(App):
    TITLE = "Islam Space Orchestrator"
    BINDINGS = [
        ("1", "section('run')", "Start analysis"), ("2", "section('agents')", "Agents"),
        ("3", "section('repository')", "Open project"), ("4", "section('reports')", "Results"),
        ("5", "section('history')", "Past runs"), ("6", "section('settings')", "Settings"),
        ("7", "section('code')", "Write code"), ("8", "section('disk')", "Save to folder"),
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
        self.welcomed = False  # The large opening scene has just played, so the short one is left out.
        self.code_draft = ("snippet.py", "", "repair")
        self.url = url
        self.project_id = project_id
        self.run_id: str | None = None
        self.mode = "activity"
        self.usage: dict = {}
        self.newer: dict = {}  # The version that can be installed in place of this one.
        self.load_account()
        self.state_key = None
        self.layout_size = None
        self.pipeline_key: PipelineReadout | None = None
        self.pipeline_image_failed = False
        self.pipeline_run_id: str | None = None
        self.pipeline_frame = None
        self.progress_from = 0.0
        self.progress_started = 0.0
        self.verdict_frame = None
        self.leaving = float("-inf")  # When the person last tried to close the app during an analysis.
        self.checked_run: str | None = None  # The last finished run after which the account was looked up.
        self.mesh_choice: bool | None = None  # None: show the mesh while a run is active.

    def load_account(self) -> None:
        self.choices_saved = account.choices_saved(self.engine)
        self.account = account.status(self.engine)
        # The code editor starts runs directly, so it waits until the AI notice was accepted once.
        self.use_model = self.account["ai"] and self.account["notice"]
        self.use_docker = bool(self.account["docker_choice"])
        self.state_key = None

    def refresh_usage(self) -> None:
        self.run_worker(self.load_usage(), exclusive=True, group="usage")

    async def load_usage(self) -> None:
        self.usage = await asyncio.to_thread(account.usage, self.engine)
        self.state_key = None

    def refresh_news(self) -> None:
        self.run_worker(self.load_news(), exclusive=True, group="news")

    async def load_news(self) -> None:
        known, self.newer = self.newer, await asyncio.to_thread(account.news, self.engine)
        self.query_one("#status-card").border_title = f"v{__version__}" + (f" · new: {self.newer['version']}" if self.newer else "")
        if self.newer and self.newer != known:
            self.notify(f"Version {self.newer['version']} is available. You have {__version__}. "
                        "Close the app with 0 to see the command that updates it.", timeout=15)

    def ask_sign_in(self, then: str = "", welcome: bool = False, workflow: str = "repair") -> None:
        def finished(result):
            self.load_account()
            if result:
                self.refresh_usage()
            self.refresh_state()
            if then:
                self.open_dialog(then, workflow)
        self.push_screen(SignInDialog(welcome), finished)

    def open_dialog(self, mode: str, workflow: str = "repair") -> None:
        """Open a window with the choices as they are now: the browser can have changed them."""
        self.load_account()

        def closed(answer):
            self.refresh_state()
            # The app asks, because a window that is closed never hears the answer.
            if answer == "sign-in":
                self.ask_sign_in(then=mode, workflow=workflow)
        self.push_screen(ConsoleDialog(mode, workflow), closed)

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
        yield Static("", id="command")
        with Horizontal(id="hero"):
            yield self.artwork("art", "terminal-astronaut.png", astronaut)
            with Vertical(id="hero-copy"):
                yield self.artwork("lettering", "terminal-wordmark.png", lettering)
                yield Static("", id="tagline")
                with Horizontal(id="quick-tools"):
                    for key, title in QUICK_TOOLS:
                        yield Button(title, id=f"tool-{key}")
            card = Static("", id="status-card")
            card.border_title = f"v{__version__}"
            yield card
        with Horizontal(id="body"):
            with panel("menu", ">_ Menu"):
                for key, symbol, label, command in MENU:
                    identifier = "exit" if command == "exit" else f"menu-{command}"
                    if command == "exit":
                        yield Static("─" * 18, id="menu-divider")
                    caption = Text.assemble((symbol, GOLD if command == "run" else CYAN),
                                            f" {label:<14}", (f" [{key}]", DIM))
                    if command == "run":
                        caption = Text("▶ Start analysis [1]", style=f"bold {GOLD}")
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
                                yield Static("→", classes="flow")
                            yield StageTile(key, title, symbol)
                    yield Static("", id="progress")
                with Horizontal(id="evidence"):
                    with panel("log-panel", "▤ Live Logs"):
                        yield HomePanel(id="home")
                        yield RichLog(id="stream", wrap=True, markup=False, highlight=False, min_width=20)
                    with panel("mesh-panel", "◈ Agent Mesh  [M]"):
                        yield AgentMesh(id="mesh")
                    with panel("summary-panel", "≡ Project Summary"):
                        yield Static("", id="summary")
        yield Static("", id="keybar")
        yield Static("", id="verdict")

    def on_mount(self):
        self.screen.set_class(self.motion, "with-motion")
        self.resize_layout(self.size.width, self.size.height)
        self.refresh_state()
        self.set_interval(0.35, self.refresh_state)
        self.query_one("#menu-run", Button).focus()
        self.refresh_usage()
        self.set_interval(120, self.refresh_usage)
        self.set_interval(3600, self.refresh_news)
        if self.account["warning"]:
            self.notify(self.account["warning"], severity="warning", timeout=20)
        if self.motion:
            self.set_interval(PIPELINE_FRAME_INTERVAL, self.paint_pipeline)
            self.set_interval(0.1, self.tick_mesh)
        if self.motion and not self.welcomed:
            self.push_screen(LaunchScreen(), lambda _: self.greet())
        else:
            self.greet()

    def greet(self) -> None:
        """Offer sign-in once, on a computer where nobody has chosen yet."""
        self.refresh_state()
        self.refresh_news()
        if self.engine.local_root and not self.account["signed_in"] and self.account["ai_choice"] is None:
            self.ask_sign_in(welcome=True)

    def on_resize(self, event):
        self.resize_layout(event.size.width, event.size.height)

    def resize_layout(self, width, height):
        if not self.screen_stack or isinstance(self.screen, ModalScreen):
            return
        self.layout_size = (width, height)
        # Two independent scales. Logs and results always keep room; pictures and shortcuts yield first.
        self.screen.set_class(width < 113, "compact")
        self.screen.set_class(width < 91, "narrow")
        self.screen.set_class(0 < height < 40, "short")
        self.screen.set_class(0 < height < 28, "tiny")
        self.screen.set_class(height >= 46, "tall")
        self.screen.set_class(
            self.image_widget is not None and not self.pipeline_image_failed and width >= 91 and height >= 28,
            "graphic-pipeline",
        )
        if width >= 113 and height >= 28:
            self.fit_banner(width, height)
        self.paint_header()

    def fit_banner(self, width: int, height: int) -> None:
        """Size the pictures from their own proportions, never from the window's."""
        large = height >= 40
        cell = cell_size()
        art = self.query_one("#art")
        columns, rows = fit(ART_RATIO, width * 28 // 100, 8 if large else 5, cell)
        if self.image_widget is None:
            columns, rows = 26, 7
        art.styles.width, art.styles.height = columns, rows
        art.display = self.image_widget is not None or large
        room = width - 4 - (columns + 2 if art.display else 0) - (32 if large else 0)
        spaced = "A I   M U L T I - A G E N T   S O F T W A R E   E N G I N E E R I N G   P L A T F O R M"
        self.query_one("#tagline", Static).update(spaced if room >= len(spaced) else "AI multi-agent software engineering platform")
        words = self.query_one("#lettering")
        if self.image_widget is None:
            words.styles.width, words.styles.height = "100%", 3
            words.update(lettering(room))
        else:
            words.styles.width, words.styles.height = fit(WORDMARK_RATIO, room, 4 if large else 3, cell)

    def paint_header(self) -> None:
        """Say whether AI is on at every window size, and who is signed in."""
        width, state = self.size.width, self.account
        name = self.usage.get("name") or state["name"]
        trouble = self.usage.get("state", "") if state["ai"] else ""
        badge = (Text(f" AI {trouble.upper()} ", f"bold #1f0507 on {RED}") if trouble else
                 Text(" AI ON ", f"bold #04110a on {GREEN}") if state["ai"] else
                 Text(" AI OFF · free local check ", f"bold #1d1300 on {GOLD}"))
        left = Text.assemble(("[ ", DIM), ("islam@dev ", GREEN), ("~/workspace ", CYAN),
                             ("» islam space orchestrator", GOLD), (" ]", DIM))
        if width < 91:
            left = Text.assemble(("Islam Space ", f"bold {GOLD}"), (f"v{__version__}", DIM))
        who = f"  {name}" if name and state["signed_in"] else ""
        gap = max(1, width - 2 - left.cell_len - badge.cell_len - len(who))
        self.query_one("#command", Static).update(Text.assemble(left, " " * gap, badge, (who, CYAN)))
        self.query_one("#keybar", Static).update(Text("  ").join(
            Text.assemble((key, f"bold {GOLD}"), (" " + label, CYAN)) for key, label in KEYBAR))
        project = self.engine.store.project(self.project_id) if self.project_id else None
        spent = self.usage if "spent" in self.usage else None
        rows = [("AI agents", trouble or ("ON" if state["ai"] else "OFF"), RED if trouble else GREEN if state["ai"] else GOLD),
                ("Account", name or ("Signed in" if state["signed_in"] else "Not signed in"), CYAN),
                ("Today", f"${spent['spent']:.2f} of ${spent['budget']:.2f}" if spent else "Free" if not state["ai"] else "–" if trouble else "…", CYAN),
                ("Project", project["name"] if project else "Not chosen", CYAN if project else GOLD)]
        self.query_one("#status-card", Static).update(Text("\n").join(
            Text.assemble((f"{label:<10}", DIM), (value[:16], f"bold {tone}")) for label, value, tone in rows))

    def action_section(self, section: str):
        if isinstance(self.screen, ModalScreen):
            return
        if section == "exit":
            self.leave()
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
            self.load_account()
            self.push_screen(CodeEditor(), lambda _: self.refresh_state())
        elif section == "disk":
            from .terminal_disk import DiskDialog
            self.push_screen(DiskDialog(), lambda _: self.refresh_state())
        else:
            self.open_dialog(section)

    def on_button_pressed(self, event: Button.Pressed):
        identifier = event.button.id or ""
        if identifier == "exit" or identifier.startswith("menu-"):
            self.action_section(identifier.removeprefix("menu-"))
        elif identifier.startswith("tool-"):
            self.open_dialog("run", identifier.removeprefix("tool-"))
        elif identifier == "home-ai" and self.engine.local_root and (
                not self.account["signed_in"] or self.account["ai"] and self.usage.get("sign_in")):
            self.ask_sign_in()
        elif identifier.startswith("home-"):
            self.action_section({"project": "repository", "ai": "settings", "start": "run"}[identifier.removeprefix("home-")])

    def leave(self):
        """Closing stops the analysis, so ask once when one is running."""
        if self.engine.busy() and monotonic() - self.leaving > 10:
            self.leaving = monotonic()
            self.notify("An analysis is still running. Press 0 again to stop it and close the app.",
                        severity="warning", timeout=10)
            return
        self.exit()

    async def action_quit(self) -> None:
        self.leave()

    def action_toggle_mesh(self):
        if isinstance(self.screen, ModalScreen):
            return
        if not self.run_id:
            self.notify("Start an analysis first. Then you can watch the agents here.")
            return
        self.mesh_choice = not self.screen.has_class("meshing")
        self.state_key = None
        self.refresh_state()

    def tick_mesh(self):
        if self.is_running and self.screen_stack and not isinstance(self.screen, ModalScreen) and self.screen.has_class("meshing"):
            self.query_one("#mesh", AgentMesh).refresh()

    def action_browser(self):
        address = f"{self.url}/?run={self.run_id}" if self.run_id else self.url
        if webbrowser.open(address):
            self.notify("Opened in your browser. It works while this window stays open.")
        else:
            self.notify(f"Open this address in your browser: {address}", timeout=30)

    def action_diff(self):
        if isinstance(self.screen, ModalScreen):
            return
        self.mode = "diff"
        self.refresh_state()

    def action_cancel_run(self):
        if self.run_id and not isinstance(self.screen, ModalScreen):
            try:
                self.engine.cancel(self.run_id)
                self.notify("Cancellation requested.")
            except ValueError:
                self.notify("This run is already finished.")

    def start_run(self, project_id: str, workflow: str, goal: str = "",custom="", *, model=None, tests=None) -> None:
        from .plans import compile_plan
        import json
        from pathlib import Path
        raw=None
        if custom.endswith(".json"):
            raw=json.loads(Path(custom).expanduser().read_text(encoding="utf-8-sig"))
            if not isinstance(raw,dict):
                raise ValueError("This file does not hold an agent plan.")
            custom=""
        model = self.use_model if model is None else model
        tests = self.use_docker if tests is None else tests
        plan=compile_plan(workflow,custom,raw,model)
        run = self.engine.start(project_id, workflow, goal, model, tests,plan=plan)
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
        return result

    def refresh_state(self):
        from .store import state_directory
        # While the app closes, its widgets disappear one by one and a timer can still fire.
        if self.engine.switching or not self.is_running:
            return
        if not self.screen_stack or isinstance(self.screen, ModalScreen):
            return
        if self.engine.local_root and self.engine.local_root!=state_directory() and self.engine.follow():
            self.project_id, self.run_id, self.usage = self.engine.recent_project(), None, {}
            self.load_account()
            self.refresh_usage()
            self.notify("The account was changed in another window. This window now uses it.")
        elif self.choices_saved != account.choices_saved(self.engine):
            self.load_account()  # The browser or another window turned AI or the tests on or off.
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
        self.paint_next(run)
        mesh = self.query_one("#mesh", AgentMesh)
        mesh.run = run
        visible = bool(run) and (self.mesh_choice if self.mesh_choice is not None
                                 else not run["finished"] and not self.screen.has_class("narrow"))
        self.screen.set_class(visible, "meshing")
        if not self.motion:
            mesh.refresh()
        if run and run["finished"] and self.checked_run != run["id"]:
            self.checked_run = run["id"]
            self.refresh_usage()  # A run changes what is left, or shows that the account was refused.
        signature = (self.run_id, self.project_id, self.mode, self.size.width, self.size.height < 30,
                     self.query_one("#progress", Static).size.width, self.query_one("#pipeline-title", Static).size.width,
                     len(run["events"]) if run else 0,
                     run["status"] if run else "idle", bool(run and run["finished"]),
                     # Lines are wrapped when they are written, so a new width needs a new writing.
                     self.query_one("#stream", RichLog).size.width)
        if signature == self.state_key:
            return
        self.state_key = signature
        status = run["status"] if run else "ready"
        color = GREEN if status == "completed" else GOLD if status in {"needs_review", "failed", "cancelled"} else CYAN
        name = WORKFLOWS[run["workflow"]] if run else "The agents, in order"
        title = self.query_one("#pipeline-title", Static)
        tag = "[ " + status.replace("_", " ").upper() + " ]"
        title.update(Text.assemble((name, DIM),
                                   (" " * max(1, title.size.width - len(name) - len(tag)), ""),
                                   (tag, f"bold {color}")))
        for key, _, _ in LINEUP:
            self.query_one(f"#step-{key}", StageTile).display(steps.get(key, "pending"))
        self.show_evidence(run, steps)
        self.paint_header()

    def next_step(self, run) -> tuple[str, str, str]:
        """What happened, what to press next, and its color."""
        if not run:
            return "Ready", "Press 1 to start" if self.project_id else "Press 3 to choose your project", CYAN
        status = run["status"]
        if status in {"queued", "running"}:
            return "Working", "Esc stops it · M shows the agents talking", CYAN
        if status == "completed" and run["changes"]:
            count = len(run["changes"])
            linked = self.engine.store.project(run["project_id"])["source"] == "linked"
            if linked and Workspace(self.engine.store).saved(run):
                return "Saved to your folder", "Press 1 to check again · 8 can undo it", GREEN
            return (f"Done · {count} file{'s' if count != 1 else ''} fixed",
                    "".join(note + " · " for note in (run.get("notice", "").split(".")[0], unfixed(run), doubt(run),
                                                         "no check exists for this language, so read them" if unread(run) else "", partial(run), untried(run)) if note)
                    + "D shows changes · " + ("8 saves to your folder" if linked else "B exports them from the web"), GREEN)
        if status == "completed" and not attention(run):
            small = len(run["findings"])
            if run.get("notice"):
                return "Done without AI", run["notice"] + " · 4 shows the free results", GOLD
            if unread(run) and not small:
                return "Done", unread(run), GOLD
            if partial(run):
                return "Done", partial(run) + " · 4 shows the full results", GOLD
            return "Done", (f"{small} small thing{'' if small == 1 else 's'} may deserve a look · 4 shows {'it' if small == 1 else 'them'}" if small
                            else "Nothing had to be changed · 4 shows the full results"), GREEN
        if status in {"completed", "needs_review"}:
            found = explain(run)
            if run["changes"]:
                linked = self.engine.store.project(run["project_id"])["source"] == "linked"
                if linked and Workspace(self.engine.store).saved(run):
                    return "Saved to your folder", "4 shows what is left · 8 can undo it · " + found["detail"], GOLD
                return (found["title"], "D shows changes · " + (("8 saves to your folder · " if linked else "B exports them from the web · ") if savable(run) else "4 shows why · ")
                        + found["detail"], GOLD)
            return (found["title"], ("1 can fix them · 4 shows them · " if found["fixable"] else "4 shows why · ") + found["detail"], GOLD)
        if status == "cancelled":
            return "Stopped", "Press 1 to start again", GOLD
        return "Could not finish", f"{run['events'][-1]['message'] if run['events'] else ''} · Press 1 to try again", RED

    def paint_next(self, run) -> None:
        title, action, color = self.next_step(run)
        seconds = self.pipeline_key.elapsed if self.pipeline_key else 0
        clock = f"   {seconds // 60}:{seconds % 60:02d}" if run else ""
        frame = (title, action, clock, self.size.width)
        if frame == self.verdict_frame:
            return
        self.verdict_frame = frame
        banner = self.query_one("#verdict", Static)
        banner.set_class(color in {GOLD, RED}, "attention")
        banner.set_class(color == CYAN, "active")
        words = Text.assemble(("✓ " if color == GREEN else "● ", f"bold {color}"), (title, f"bold {color}"),
                              ("  │  ", DIM), (action, "bold"), (clock, DIM), no_wrap=True, overflow="ellipsis")
        room = self.size.width - 8 - words.cell_len
        extra = "   [B] Web version   [M] Agents talking"
        if room >= len(extra):
            words.append(extra, CYAN)
        banner.update(words)

    def progress_fill(self, now: float) -> float:
        target = self.pipeline_key.percent if self.pipeline_key else 0
        if not self.motion:
            return target
        remaining = max(0, 1 - (now - self.progress_started) / PIPELINE_TRANSITION)
        return target + (self.progress_from - target) * remaining ** 3

    def paint_pipeline(self) -> None:
        pipeline = self.pipeline_key
        if pipeline is None or not self.is_running or not self.screen_stack or isinstance(self.screen, ModalScreen) or not self.screen.query("#progress"):
            return
        now = monotonic()
        fill = round(self.progress_fill(now), 1)
        stripe = int(now * 36) % 24 if self.motion and pipeline.status == "running" else 0
        graphical = self.screen.has_class("graphic-pipeline")
        output = self.query_one("#progress", Static)
        length = max(12, min(44, output.size.width - 48))
        artwork = self.query_one("#pipeline-art") if graphical else None
        area = artwork.size if graphical else output.size
        canvas = width_for(area.width, area.height, cell_size()) if graphical and area.width and area.height else 0
        frame = (pipeline, fill, stripe, graphical, length, canvas)
        if frame == self.pipeline_frame:
            return
        self.pipeline_frame = frame
        if graphical:
            frame_image = render_pipeline(PIPELINE_LABELS, pipeline, fill=fill, stripe_offset=stripe,
                                          **({"width": canvas} if canvas else {}))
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
        guide = not run and self.mode == "activity"
        self.query_one("#home", HomePanel).display = guide
        stream.display = not guide
        self.screen.set_class(guide, "guiding")
        project = self.engine.store.project(self.project_id) if self.project_id else None
        metrics = run["metrics"] if run else {}
        checks = run["checks"]["after"] if run else []
        measured = [item for item in checks if item["status"] in {"passed", "failed"}]
        fields = [
            ("Project", (project or {}).get("name", "No project")),
            ("Languages", ", ".join(metrics.get("languages", [])) or "Pending"),
            ("Files", str(len(project["files"])) if project else "0"),
            ("Lines", str(sum(len(source.splitlines()) for source in project["files"].values())) if project else "0"),
            ("Findings", str(len(run["findings"])) if run else "0"),
            ("Proposals", str(len(run["changes"])) if run else "0"),
            ("Checks", f'{metrics.get("passed", 0)} / {len(measured)}' if measured else "Pending"),
            ("AI", ("ON" if run["model"] == "hosted" else "OFF") if run else
             "OFF" if not self.account["ai"] else self.usage.get("state") or "ON"),
        ]
        summary = Text()
        for label, item in fields:
            summary.append(f"{label:<11} : ", DIM)
            summary.append(item + "\n", CYAN)
        self.query_one("#summary", Static).update(summary)
        if guide:
            log.border_title = "◆ Start here"
            self.query_one("#home", HomePanel).show(project, self.account, self.usage)
            return
        if not run:
            stream.write("Nothing here yet. Press 1 to start an analysis.")
            return
        if self.mode == "agents":
            for key, label, _ in LINEUP:
                state = steps.get(key, "pending")
                stream.write(Text.assemble((f"{label:<13}", CYAN), (state.upper(), TONE.get(state, DIM))))
        elif self.mode == "reports":
            if run.get("quality"):
                gate = run["quality"]
                if gate["after"] is None:
                    stream.write(Text("No grade. " + gate["reasons"][-1], GOLD))
                else:
                    stream.write(Text(f"Grade {gate['after']}/100   {'PASS' if gate['passed'] else 'HOLD'}", CYAN))
                    for reason in gate["reasons"]:
                        stream.write(Text("- " + reason, GOLD))
            if "ai_cost" in run:
                stream.write(Text(f"Hosted AI  {run['model_calls']} calls  USD {run['ai_cost']:.8f}", CYAN))
                for stage, stats in run.get("coverage", {}).items():
                    reviewed = f"{stats['reviewed']} of " if stats.get("skipped") else ""
                    parts = f" in {stats['batches']} parts" if stats["batches"] > 1 else ""
                    stream.write(Text(f"{stage.title()} read {reviewed}{count(stats['eligible'], 'file')}{parts}", CYAN))
                for stage, note in run["ai_notes"].items():
                    stream.write(Text.assemble((stage.title() + "  ", GOLD), note))
            states = outcomes(run)
            for number, finding in enumerate(run["findings"]):
                state = states[number] if states else ""
                stream.write(Text.assemble((finding["severity"].upper().ljust(9), GOLD),
                                           (f'{finding["path"]}:{finding["line"]}   ', CYAN), finding["title"],
                                           (f"   {state}", GREEN if state == "fixed" else GOLD)))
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

