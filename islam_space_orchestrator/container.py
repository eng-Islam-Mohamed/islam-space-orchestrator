"""Single-operator Docker dashboard with a separate persistent workspace."""
from .api import web_app
from .engine import Engine
from .store import state_directory


def factory():
    return web_app(Engine(state_directory()), container=True)

