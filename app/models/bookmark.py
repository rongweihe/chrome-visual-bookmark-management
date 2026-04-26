from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal


BookmarkType = Literal["folder", "bookmark"]


@dataclass
class ParsedBookmarkNode:
    type: BookmarkType
    title: str
    url: str | None = None
    icon: str | None = None
    add_date: str | None = None
    last_modified: str | None = None
    children: list["ParsedBookmarkNode"] = field(default_factory=list)


@dataclass
class BookmarkNode:
    id: str
    parent_id: str | None
    type: BookmarkType
    title: str
    url: str | None
    icon: str | None
    add_date: str | None
    last_modified: str | None
    sort_order: int
    created_at: str
    updated_at: str

