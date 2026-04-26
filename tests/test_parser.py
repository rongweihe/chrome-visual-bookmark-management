from pathlib import Path

from app.parsers.chrome_bookmark_parser import parse_chrome_bookmarks


def test_parse_chrome_bookmark_tree() -> None:
    html = Path("tests/fixtures/chrome_sample.html").read_text(encoding="utf-8")

    root = parse_chrome_bookmarks(html)

    assert root.title == "全部书签"
    assert len(root.children) == 1
    bar = root.children[0]
    assert bar.type == "folder"
    assert bar.title == "Bookmarks Bar"
    assert bar.children[0].type == "bookmark"
    assert bar.children[0].url == "https://example.com"
    assert bar.children[1].title == "Tools"
    assert bar.children[1].children[0].title == "FastAPI"

