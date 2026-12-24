"""Strict request bodies for the disk API. Unexpected fields are rejected."""

from ..checked import Field, Model


class PairInput(Model, strict=True):
    code: str = Field(min_length=6, max_length=20)


class PreviewInput(Model, strict=True):
    run_id: str = Field(min_length=12, max_length=12, pattern="[a-f0-9]{12}")


class RollbackPreviewInput(Model, strict=True):
    transaction_id: str = Field(min_length=12, max_length=12, pattern="[a-f0-9]{12}")


class CommitInput(Model, strict=True):
    preview_id: str = Field(min_length=12, max_length=12, pattern="[a-f0-9]{12}")
    confirm: str = Field(max_length=200)


class LinkInput(Model, strict=True):
    path: str = Field(min_length=3, max_length=400)


class RefreshInput(Model, strict=True):
    replace_snapshot: bool = False
