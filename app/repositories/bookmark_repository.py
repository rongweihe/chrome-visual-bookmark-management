from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from app.config import DATABASE_PATH
from app.database import get_connection, init_database
from app.models.bookmark import ParsedBookmarkNode


ROOT_ID = "root"


class BookmarkRepository:
    def __init__(self, database_path: Path = DATABASE_PATH) -> None:
        self.database_path = database_path
        init_database(database_path)
        self.ensure_root()

    def ensure_root(self) -> None:
        now = _now()
        with get_connection(self.database_path) as connection:
            connection.execute(
                """
                INSERT OR IGNORE INTO bookmark_nodes (
                    id, parent_id, type, title, url, icon, add_date, last_modified,
                    sort_order, created_at, updated_at
                ) VALUES (?, NULL, 'folder', ?, NULL, NULL, NULL, NULL, 0, ?, ?)
                """,
                (ROOT_ID, "全部书签", now, now),
            )

    def replace_with_tree(self, root: ParsedBookmarkNode) -> None:
        now = _now()
        with get_connection(self.database_path) as connection:
            connection.execute("DELETE FROM bookmark_nodes WHERE id != ?", (ROOT_ID,))
            connection.execute(
                "UPDATE bookmark_nodes SET updated_at = ? WHERE id = ?",
                (now, ROOT_ID),
            )
            self._insert_children(connection, ROOT_ID, root.children)

    def create_node(
        self,
        *,
        parent_id: str,
        node_type: str,
        title: str,
        url: str | None = None,
        icon: str | None = None,
        add_date: str | None = None,
        last_modified: str | None = None,
    ) -> dict[str, Any]:
        self._require_folder(parent_id)
        now = _now()
        node_id = uuid4().hex
        sort_order = self._next_sort_order(parent_id)
        with get_connection(self.database_path) as connection:
            connection.execute(
                """
                INSERT INTO bookmark_nodes (
                    id, parent_id, type, title, url, icon, add_date, last_modified,
                    sort_order, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    node_id,
                    parent_id,
                    node_type,
                    title,
                    url,
                    icon,
                    add_date,
                    last_modified,
                    sort_order,
                    now,
                    now,
                ),
            )
        return self.get_node(node_id)

    def get_node(self, node_id: str) -> dict[str, Any]:
        with get_connection(self.database_path) as connection:
            row = connection.execute(
                "SELECT * FROM bookmark_nodes WHERE id = ?",
                (node_id,),
            ).fetchone()
        if row is None:
            raise ValueError("节点不存在。")
        return _row_to_dict(row)

    def list_children(self, parent_id: str) -> list[dict[str, Any]]:
        with get_connection(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT * FROM bookmark_nodes
                WHERE parent_id = ?
                ORDER BY sort_order ASC, title ASC
                """,
                (parent_id,),
            ).fetchall()
        return [_row_to_dict(row) for row in rows]

    def get_tree(self, root_id: str = ROOT_ID) -> dict[str, Any]:
        with get_connection(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT * FROM bookmark_nodes
                ORDER BY parent_id ASC, sort_order ASC, title ASC
                """
            ).fetchall()

        nodes = [_row_to_dict(row) | {"children": []} for row in rows]
        by_id = {node["id"]: node for node in nodes}
        for node in nodes:
            parent_id = node["parent_id"]
            if parent_id and parent_id in by_id:
                by_id[parent_id]["children"].append(node)

        if root_id not in by_id:
            raise ValueError("根节点不存在。")
        return by_id[root_id]

    def update_node(
        self,
        node_id: str,
        *,
        title: str | None = None,
        url: str | None = None,
    ) -> dict[str, Any]:
        node = self.get_node(node_id)
        if node_id == ROOT_ID:
            raise ValueError("根节点不能编辑。")

        new_title = title if title is not None else node["title"]
        new_url = url if url is not None else node["url"]
        now = _now()
        with get_connection(self.database_path) as connection:
            connection.execute(
                """
                UPDATE bookmark_nodes
                SET title = ?, url = ?, updated_at = ?
                WHERE id = ?
                """,
                (new_title, new_url, now, node_id),
            )
        return self.get_node(node_id)

    def delete_node(self, node_id: str) -> None:
        if node_id == ROOT_ID:
            raise ValueError("根节点不能删除。")
        self.get_node(node_id)
        with get_connection(self.database_path) as connection:
            connection.execute("DELETE FROM bookmark_nodes WHERE id = ?", (node_id,))

    def move_node(
        self,
        node_id: str,
        *,
        parent_id: str,
        sort_order: int | None = None,
    ) -> dict[str, Any]:
        if node_id == ROOT_ID:
            raise ValueError("根节点不能移动。")
        node = self.get_node(node_id)
        parent = self._require_folder(parent_id)
        if node["type"] == "folder" and self._is_descendant(parent["id"], node_id):
            raise ValueError("不能把文件夹移动到自己的子文件夹里。")

        target_order = sort_order if sort_order is not None else self._next_sort_order(parent_id)
        now = _now()
        with get_connection(self.database_path) as connection:
            connection.execute(
                """
                UPDATE bookmark_nodes
                SET parent_id = ?, sort_order = ?, updated_at = ?
                WHERE id = ?
                """,
                (parent_id, target_order, now, node_id),
            )
        self.compact_sort_order(node["parent_id"])
        self.compact_sort_order(parent_id)
        return self.get_node(node_id)

    def reorder(self, parent_id: str, ordered_ids: list[str]) -> list[dict[str, Any]]:
        self._require_folder(parent_id)
        existing = self.list_children(parent_id)
        existing_ids = {node["id"] for node in existing}
        if set(ordered_ids) != existing_ids:
            raise ValueError("排序列表和当前文件夹内容不一致。")

        now = _now()
        with get_connection(self.database_path) as connection:
            for index, node_id in enumerate(ordered_ids):
                connection.execute(
                    """
                    UPDATE bookmark_nodes
                    SET sort_order = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (index, now, node_id),
                )
        return self.list_children(parent_id)

    def search(self, query: str) -> list[dict[str, Any]]:
        like = f"%{query.strip()}%"
        with get_connection(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT * FROM bookmark_nodes
                WHERE id != ?
                  AND (title LIKE ? OR COALESCE(url, '') LIKE ?)
                ORDER BY type ASC, title ASC
                LIMIT 100
                """,
                (ROOT_ID, like, like),
            ).fetchall()
        return [_row_to_dict(row) for row in rows]

    def path_for(self, node_id: str) -> list[dict[str, str]]:
        path = []
        current = self.get_node(node_id)
        while current["parent_id"]:
            path.append({"id": current["id"], "title": current["title"], "type": current["type"]})
            current = self.get_node(current["parent_id"])
        path.reverse()
        return path

    def compact_sort_order(self, parent_id: str | None) -> None:
        if parent_id is None:
            return
        children = self.list_children(parent_id)
        now = _now()
        with get_connection(self.database_path) as connection:
            for index, child in enumerate(children):
                connection.execute(
                    """
                    UPDATE bookmark_nodes
                    SET sort_order = ?, updated_at = ?
                    WHERE id = ?
                    """,
                    (index, now, child["id"]),
                )

    def _insert_children(
        self,
        connection: Any,
        parent_id: str,
        children: list[ParsedBookmarkNode],
    ) -> None:
        now = _now()
        for index, child in enumerate(children):
            node_id = uuid4().hex
            connection.execute(
                """
                INSERT INTO bookmark_nodes (
                    id, parent_id, type, title, url, icon, add_date, last_modified,
                    sort_order, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    node_id,
                    parent_id,
                    child.type,
                    child.title,
                    child.url,
                    child.icon,
                    child.add_date,
                    child.last_modified,
                    index,
                    now,
                    now,
                ),
            )
            if child.children:
                self._insert_children(connection, node_id, child.children)

    def _next_sort_order(self, parent_id: str) -> int:
        with get_connection(self.database_path) as connection:
            row = connection.execute(
                """
                SELECT COALESCE(MAX(sort_order), -1) + 1 AS next_order
                FROM bookmark_nodes
                WHERE parent_id = ?
                """,
                (parent_id,),
            ).fetchone()
        return int(row["next_order"])

    def _require_folder(self, node_id: str) -> dict[str, Any]:
        node = self.get_node(node_id)
        if node["type"] != "folder":
            raise ValueError("目标节点不是文件夹。")
        return node

    def _is_descendant(self, candidate_id: str, ancestor_id: str) -> bool:
        current = self.get_node(candidate_id)
        while current["parent_id"]:
            if current["parent_id"] == ancestor_id:
                return True
            current = self.get_node(current["parent_id"])
        return False


def _row_to_dict(row: Any) -> dict[str, Any]:
    return {
        "id": row["id"],
        "parent_id": row["parent_id"],
        "type": row["type"],
        "title": row["title"],
        "url": row["url"],
        "icon": row["icon"],
        "add_date": row["add_date"],
        "last_modified": row["last_modified"],
        "sort_order": row["sort_order"],
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

