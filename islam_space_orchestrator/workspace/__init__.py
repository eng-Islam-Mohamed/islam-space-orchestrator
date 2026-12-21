"""Opt-in direct editing of an explicitly linked local folder.

Snapshot workflows never write to disk. Only the service in this package may,
and only after a verified preview and a separate confirmation.
"""

from .service import Workspace, disabled

__all__ = ["Workspace", "disabled"]
