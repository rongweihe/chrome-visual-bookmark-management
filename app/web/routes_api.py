from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.services.bookmark_service import BookmarkService


router = APIRouter(prefix="/api")


class ImportPayload(BaseModel):
    filename: str = Field(default="bookmarks.html")
    content: str


class FolderPayload(BaseModel):
    parent_id: str = "root"
    title: str


class BookmarkPayload(BaseModel):
    parent_id: str = "root"
    title: str
    url: str


class MovePayload(BaseModel):
    parent_id: str
    sort_order: Optional[int] = None


class ReorderPayload(BaseModel):
    parent_id: str
    ordered_ids: list[str]


def get_service() -> BookmarkService:
    return BookmarkService()


@router.post("/import")
def import_bookmarks(payload: ImportPayload) -> dict:
    try:
        return get_service().import_html(payload.content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/tree")
def get_tree() -> dict:
    return get_service().get_tree()


@router.get("/folders/{folder_id}/children")
def list_children(folder_id: str) -> list[dict]:
    try:
        return get_service().list_children(folder_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/folders")
def create_folder(payload: FolderPayload) -> dict:
    try:
        return get_service().create_folder(payload.parent_id, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/folders/{node_id}")
def update_folder(node_id: str, payload: FolderPayload) -> dict:
    try:
        return get_service().update_folder(node_id, payload.title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/bookmarks")
def create_bookmark(payload: BookmarkPayload) -> dict:
    try:
        return get_service().create_bookmark(payload.parent_id, payload.title, payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/bookmarks/{node_id}")
def update_bookmark(node_id: str, payload: BookmarkPayload) -> dict:
    try:
        return get_service().update_bookmark(node_id, payload.title, payload.url)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/nodes/{node_id}")
def delete_node(node_id: str) -> dict:
    try:
        get_service().delete_node(node_id)
        return {"message": "删除成功。"}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/nodes/{node_id}/move")
def move_node(node_id: str, payload: MovePayload) -> dict:
    try:
        return get_service().move_node(
            node_id,
            payload.parent_id,
            payload.sort_order,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/nodes/reorder")
def reorder(payload: ReorderPayload) -> list[dict]:
    try:
        return get_service().reorder(payload.parent_id, payload.ordered_ids)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/search")
def search(q: str = "") -> list[dict]:
    return get_service().search(q)


@router.get("/export")
def export_bookmarks() -> Response:
    html = get_service().export_html()
    headers = {
        "Content-Disposition": 'attachment; filename="bookmarks_export.html"',
    }
    return Response(
        content=html,
        media_type="text/html; charset=utf-8",
        headers=headers,
    )
