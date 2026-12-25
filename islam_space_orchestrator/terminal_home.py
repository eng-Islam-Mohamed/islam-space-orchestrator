"""The console's guided start: three steps, sign-in, and opening a project."""

import asyncio
from pathlib import Path

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import ModalScreen
from textual.widgets import Button, Checkbox, Input, Static

from . import account
from .messages import PROBLEMS, explain
from .quality import count
from .sources import left_out, open_source, unquoted
from .workspace import Workspace

CYAN, GOLD, GREEN, RED, DIM = "#78dff4", "#ffcd62", "#61efa1", "#ff777c", "#9cb2c1"
NOTICE = ("First AI run: your code is sent to external AI services and uses your account's daily budget. "
          "Files that look like secrets are left out, but check your code first. This is shown once.")


class Tick(Checkbox):
    """A checkbox that is visibly empty when it is off."""

    @property
    def _button(self):
        self.BUTTON_INNER = "✓" if self.value else " "
        return super()._button


def open_location(engine, location: str) -> tuple[str, str]:
    """Open a folder, file, ZIP or Git URL. Returns the project and what the user should know about it.

    A folder is linked, which only reads it, so that fixes can be saved back later.
    """
    location, skipped = unquoted(location), []

    def copy(note: str = "") -> tuple[str, str]:
        name, kind, files, place = open_source(location, skipped=skipped)
        project = engine.store.add_project(name, kind, files, place)
        return project["id"], f"{note or f'Opened {name}: {count(len(files), "file")}.'} {left_out(skipped)}".strip()

    if "://" in location or location.startswith("git@"):
        return copy()
    path = Path(location).expanduser()
    if location and path.is_dir():
        space = Workspace(engine.store)
        try:
            status = space.link(str(path))
            if status.get("existing") and status["state"] == "changed_on_disk":
                status = space.refresh(status["project_id"])
            return status["project_id"], f"Opened {status['name']}: {count(status['files'], 'file')}. {left_out(status['skipped'])}".strip()
        except (OSError, ValueError) as error:
            return copy(f"Opened as a copy, so fixes cannot be saved back to it. {explain(error)}")
    return copy("Opened as a copy. Open its folder if you want to save fixes back.")


class Dialog(ModalScreen):
    """A dialog whose buttons stay visible while its content scrolls in small windows."""

    BINDINGS = [("escape", "close", "Close")]

    @property
    def small(self) -> bool:
        return self.app.size.height < 34

    def on_mount(self):
        self.fit(self.app.size.height)

    def on_resize(self, event):
        self.fit(event.size.height)

    def fit(self, height: int):
        self.query_one("#dialog-body").styles.max_height = max(4, height - (8 if self.small else 12))
        self.query_one("#dialog").set_class(self.small, "tight")

    def action_close(self):
        self.dismiss(None)


class SignInDialog(Dialog):
    """Paste the token the operator gave you, or continue without AI. Dismisses with True once signed in."""

    def __init__(self, welcome: bool = False):
        super().__init__()
        self.welcome = welcome

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Static("WELCOME TO ISLAM SPACE" if self.welcome else "SIGN IN TO USE AI", classes="dialog-title")
            with VerticalScroll(id="dialog-body"):
                if self.welcome:
                    yield Static("It checks your code, fixes problems and shows you every change. "
                                 "Nothing is saved to your folder until you say so.", classes="dialog-text")
                yield Static("AI agents find and fix the most. To use them, paste the access token you were given.",
                             classes="dialog-text")
                yield Input(placeholder="iso_usr_…", password=True, id="token", compact=self.small)
                yield Static("", id="token-error")
                yield Static("No token? Ask the person who gave you Islam Space. "
                             "The free local check works without one.", classes="dialog-note")
            with Horizontal(classes="dialog-actions"):
                yield Button("Sign in", variant="primary", id="sign-in")
                yield Button("Continue free without AI", id="stay-local")

    def on_mount(self):
        super().on_mount()
        self.query_one("#token", Input).focus()

    async def on_input_submitted(self, event: Input.Submitted):
        await self.submit()

    async def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "stay-local":
            account.remember(self.app.engine, ai=False)
            self.dismiss(False)
        else:
            await self.submit()

    async def submit(self):
        button, message = self.query_one("#sign-in", Button), self.query_one("#token-error", Static)
        token = self.query_one("#token", Input).value
        if button.disabled:
            return
        button.disabled = True
        message.update(Text("Signing in…", CYAN))
        try:
            result = await asyncio.to_thread(account.sign_in, self.app.engine, token, self.app.project_id)
        except PROBLEMS as error:
            message.update(Text(explain(error), RED))
            button.disabled = False
            return
        self.app.project_id, self.app.run_id = result["project_id"], None
        self.app.notify(f"Welcome, {result['name']}. AI is on.")
        self.dismiss(True)


class HomeStep(Horizontal):
    """One step of the start screen. Its sentence can need a second line in a small window."""

    def on_resize(self, event):
        self.parent.make_room()


class HomePanel(VerticalScroll):
    """What to do first, with the current answer beside each step."""

    can_focus = False
    STEPS = (("project", "Choose"), ("ai", "Change"), ("start", "Start"))

    def compose(self) -> ComposeResult:
        yield Static("", id="home-intro")
        for number, (key, label) in enumerate(self.STEPS, 1):
            with HomeStep(classes="home-step"):
                yield Static(Text(str(number), f"bold {GOLD}"), classes="home-number")
                yield Static("", id=f"home-text-{key}", classes="home-text")
                yield Button(label, id=f"home-{key}", variant="primary" if key == "start" else "default")
        yield Static("", id="home-more")

    def on_resize(self, event):
        self.make_room()

    def make_room(self):
        # The three steps matter most, so the sentences around them give way first.
        steps = sum(step.outer_size.height + step.styles.margin.bottom for step in self.query(".home-step"))
        room = self.size.height
        self.query_one("#home-intro").display = room > steps
        self.query_one("#home-more").display = room > steps + 1

    def show(self, project: dict | None, state: dict, usage: dict):
        self.query_one("#home-intro", Static).update(
            Text("It checks your code and fixes problems. You approve every change.", DIM))

        def step(key, title, value, tone, detail, action):
            self.query_one(f"#home-text-{key}", Static).update(Text.assemble(
                (title + "  ", "bold"), (value, f"bold {tone}"), ("\n" + detail, DIM)))
            self.query_one(f"#home-{key}", Button).label = action

        if project:
            step("project", "Your project", project["name"], GREEN,
                 f"{len(project['files'])} file{'s' if len(project['files']) != 1 else ''}" + ("" if project["source"] == "linked" else " · opened as a copy"),
                 "Change [3]")
        else:
            step("project", "Your project", "not chosen yet", GOLD, "A folder, a ZIP or a Git link.",
                 "Choose [3]")
        if state["ai"] and usage.get("error"):
            step("ai", "AI agents", usage["state"].upper(), RED, usage["error"] + " The free check still runs.",
                 "Sign in" if usage.get("sign_in") else "Settings [6]")
        elif state["ai"]:
            spent = (f" · ${usage['spent']:.2f} of ${usage['budget']:.2f} used today" if "spent" in usage else "")
            step("ai", "AI agents", "ON", GREEN, "Signed in" + (f" as {usage.get('name') or state['name']}"
                 if usage.get("name") or state["name"] else "") + spent, "Change [6]")
        elif state["signed_in"]:
            step("ai", "AI agents", "OFF", GOLD, "Only the free local check will run.", "Turn on [6]")
        else:
            step("ai", "AI agents", "OFF", GOLD, "Sign in to turn them on, or use the free local check.", "Sign in [6]")
        step("start", "Start", "", DIM, "You review every change.", "Start [1]")
        self.query_one("#home-start", Button).disabled = not project
        self.query_one("#home-more", Static).update(Text(
            "Just looking? Press 5 to open the finished sample, Signal Lab." if not project else
            "Your last results are under Past runs [5].", DIM))
