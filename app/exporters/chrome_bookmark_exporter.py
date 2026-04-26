from __future__ import annotations

from html import escape
from time import time
from typing import Any


def export_chrome_bookmarks(root: dict[str, Any]) -> str:
    lines = [
        "<!DOCTYPE NETSCAPE-Bookmark-file-1>",
        '<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">',
        "<TITLE>Bookmarks</TITLE>",
        "<H1>Bookmarks</H1>",
        "<DL><p>",
    ]

    for child in root.get("children", []):
        _append_node(lines, child, indent=1)

    lines.append("</DL><p>")
    return "\n".join(lines) + "\n"


def _append_node(lines: list[str], node: dict[str, Any], indent: int) -> None:
    prefix = "    " * indent
    if node["type"] == "folder":
        lines.append(f"{prefix}<DT><H3{_folder_attrs(node)}>{escape(node['title'])}</H3>")
        lines.append(f"{prefix}<DL><p>")
        for child in node.get("children", []):
            _append_node(lines, child, indent + 1)
        lines.append(f"{prefix}</DL><p>")
        return

    lines.append(
        f"{prefix}<DT><A{_bookmark_attrs(node)}>{escape(node['title'])}</A>"
    )


def _folder_attrs(node: dict[str, Any]) -> str:
    attrs = []
    add_date = node.get("add_date") or str(int(time()))
    attrs.append(("ADD_DATE", add_date))
    if node.get("last_modified"):
        attrs.append(("LAST_MODIFIED", node["last_modified"]))
    return "".join(f' {key}="{escape(str(value), quote=True)}"' for key, value in attrs)


def _bookmark_attrs(node: dict[str, Any]) -> str:
    attrs = []
    if node.get("url"):
        attrs.append(("HREF", node["url"]))
    add_date = node.get("add_date") or str(int(time()))
    attrs.append(("ADD_DATE", add_date))
    if node.get("icon"):
        attrs.append(("ICON", node["icon"]))
    return "".join(f' {key}="{escape(str(value), quote=True)}"' for key, value in attrs)

