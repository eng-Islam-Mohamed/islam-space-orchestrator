"""Strict request bodies for the disk API. Unexpected fields are rejected."""

from pydantic import BaseModel, ConfigDict, Field


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")


class PairInput(Strict):
    code: str = Field(min_length=6, max_length=20)


class PreviewInput(Strict):
    run_id: str = Field(min_length=12, max_length=12, pattern="^[a-f0-9]{12}$")


class RollbackPreviewInput(Strict):
    transaction_id: str = Field(min_length=12, max_length=12, pattern="^[a-f0-9]{12}$")


class CommitInput(Strict):
    preview_id: str = Field(min_length=12, max_length=12, pattern="^[a-f0-9]{12}$")
    confirm: str = Field(max_length=200)


class LinkInput(Strict):
    path: str = Field(min_length=3, max_length=400)


class RefreshInput(Strict):
    replace_snapshot: bool = False
