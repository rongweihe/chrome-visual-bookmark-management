from __future__ import annotations

from typing import Any

from app.exporters.chrome_bookmark_exporter import export_chrome_bookmarks
from app.parsers.chrome_bookmark_parser import parse_chrome_bookmarks
from app.repositories.bookmark_repository import BookmarkRepository, ROOT_ID


class BookmarkService:
    def __init__(self, repository: BookmarkRepository | None = None) -> None:
        self.repository = repository or BookmarkRepository()

    def import_html(self, html: str) -> dict[str, Any]:
        if not html.strip():
            raise ValueError("上传文件内容为空。")
        root = parse_chrome_bookmarks(html)
        self.repository.replace_with_tree(root)
        tree = self.repository.get_tree()
        return {
            "message": "导入成功。",
            "folder_count": _count_type(tree, "folder") - 1,
            "bookmark_count": _count_type(tree, "bookmark"),
            "tree": tree,
        }

    def export_html(self) -> str:
        tree = self.repository.get_tree()
        return export_chrome_bookmarks(tree)

    def get_tree(self) -> dict[str, Any]:
        return self.repository.get_tree()

    def list_children(self, folder_id: str) -> list[dict[str, Any]]:
        return self.repository.list_children(folder_id)

    def create_folder(self, parent_id: str, title: str) -> dict[str, Any]:
        title = _require_title(title)
        return self.repository.create_node(
            parent_id=parent_id or ROOT_ID,
            node_type="folder",
            title=title,
        )

    def update_folder(self, node_id: str, title: str) -> dict[str, Any]:
        node = self.repository.get_node(node_id)
        if node["type"] != "folder":
            raise ValueError("节点不是文件夹。")
        return self.repository.update_node(node_id, title=_require_title(title))

    def create_bookmark(self, parent_id: str, title: str, url: str) -> dict[str, Any]:
        title = _require_title(title)
        url = _require_url(url)
        return self.repository.create_node(
            parent_id=parent_id or ROOT_ID,
            node_type="bookmark",
            title=title,
            url=url,
        )

    def update_bookmark(self, node_id: str, title: str, url: str) -> dict[str, Any]:
        node = self.repository.get_node(node_id)
        if node["type"] != "bookmark":
            raise ValueError("节点不是书签。")
        return self.repository.update_node(
            node_id,
            title=_require_title(title),
            url=_require_url(url),
        )

    def delete_node(self, node_id: str) -> None:
        self.repository.delete_node(node_id)

    def move_node(
        self,
        node_id: str,
        parent_id: str,
        sort_order: int | None = None,
    ) -> dict[str, Any]:
        return self.repository.move_node(
            node_id,
            parent_id=parent_id or ROOT_ID,
            sort_order=sort_order,
        )

    def reorder(self, parent_id: str, ordered_ids: list[str]) -> list[dict[str, Any]]:
        return self.repository.reorder(parent_id or ROOT_ID, ordered_ids)

    def search(self, query: str) -> list[dict[str, Any]]:
        query = query.strip()
        if not query:
            return []
        results = self.repository.search(query)
        enriched = []
        for node in results:
            path = self.repository.path_for(node["id"])
            enriched.append(node | {"path": path})
        return enriched


def _count_type(node: dict[str, Any], node_type: str) -> int:
    count = 1 if node["type"] == node_type else 0
    return count + sum(_count_type(child, node_type) for child in node.get("children", []))


def _require_title(title: str) -> str:
    clean = " ".join(title.split())
    if not clean:
        raise ValueError("标题不能为空。")
    return clean


def _require_url(url: str) -> str:
    clean = url.strip()
    if not clean:
        raise ValueError("URL 不能为空。")
    if "://" not in clean and not clean.startswith(("chrome://", "about:", "file:")):
        clean = f"https://{clean}"
    return clean

