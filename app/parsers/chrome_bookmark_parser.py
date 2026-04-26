from __future__ import annotations

from html.parser import HTMLParser

from app.models.bookmark import ParsedBookmarkNode


class ChromeBookmarkParser(HTMLParser):
    """Parse Chrome's Netscape-style bookmark HTML into a folder tree."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.root = ParsedBookmarkNode(type="folder", title="全部书签")
        self._folder_stack: list[ParsedBookmarkNode] = [self.root]
        self._pending_folder: ParsedBookmarkNode | None = None
        self._current_tag: str | None = None
        self._current_attrs: dict[str, str] = {}
        self._text_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        if tag in {"h3", "a"}:
            self._current_tag = tag
            self._current_attrs = {
                key.lower(): value or "" for key, value in attrs if key
            }
            self._text_parts = []
            return

        if tag == "dl" and self._pending_folder is not None:
            self._folder_stack.append(self._pending_folder)
            self._pending_folder = None

    def handle_data(self, data: str) -> None:
        if self._current_tag:
            self._text_parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "h3" and self._current_tag == "h3":
            title = self._clean_text()
            folder = ParsedBookmarkNode(
                type="folder",
                title=title or "未命名文件夹",
                add_date=self._current_attrs.get("add_date"),
                last_modified=self._current_attrs.get("last_modified"),
            )
            self._folder_stack[-1].children.append(folder)
            self._pending_folder = folder
            self._reset_current()
            return

        if tag == "a" and self._current_tag == "a":
            title = self._clean_text()
            bookmark = ParsedBookmarkNode(
                type="bookmark",
                title=title or self._current_attrs.get("href", "未命名书签"),
                url=self._current_attrs.get("href"),
                icon=self._current_attrs.get("icon"),
                add_date=self._current_attrs.get("add_date"),
                last_modified=self._current_attrs.get("last_modified"),
            )
            self._folder_stack[-1].children.append(bookmark)
            self._reset_current()
            return

        if tag == "dl" and len(self._folder_stack) > 1:
            self._folder_stack.pop()

    def parse(self, html: str) -> ParsedBookmarkNode:
        self.feed(html)
        self.close()
        if not self.root.children:
            raise ValueError("没有在文件中找到 Chrome 书签数据。")
        return self.root

    def _clean_text(self) -> str:
        return " ".join("".join(self._text_parts).split())

    def _reset_current(self) -> None:
        self._current_tag = None
        self._current_attrs = {}
        self._text_parts = []


def parse_chrome_bookmarks(html: str) -> ParsedBookmarkNode:
    return ChromeBookmarkParser().parse(html)

