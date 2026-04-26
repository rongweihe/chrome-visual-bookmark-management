from pathlib import Path

from app.repositories.bookmark_repository import BookmarkRepository
from app.services.bookmark_service import BookmarkService


def test_import_and_export(tmp_path: Path) -> None:
    repository = BookmarkRepository(tmp_path / "bookmarks.sqlite3")
    service = BookmarkService(repository)
    html = Path("tests/fixtures/chrome_sample.html").read_text(encoding="utf-8")

    result = service.import_html(html)

    assert result["bookmark_count"] == 2
    assert result["folder_count"] == 2
    exported = service.export_html()
    assert "Bookmarks Bar" in exported
    assert "https://fastapi.tiangolo.com" in exported

