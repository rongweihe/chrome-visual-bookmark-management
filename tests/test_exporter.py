from app.exporters.chrome_bookmark_exporter import export_chrome_bookmarks


def test_export_chrome_bookmarks_html() -> None:
    html = export_chrome_bookmarks(
        {
            "id": "root",
            "type": "folder",
            "title": "全部书签",
            "children": [
                {
                    "id": "folder-1",
                    "type": "folder",
                    "title": "工作",
                    "add_date": "1710000000",
                    "last_modified": None,
                    "children": [
                        {
                            "id": "bookmark-1",
                            "type": "bookmark",
                            "title": "Example",
                            "url": "https://example.com",
                            "add_date": "1710000001",
                            "icon": None,
                        }
                    ],
                }
            ],
        }
    )

    assert "<!DOCTYPE NETSCAPE-Bookmark-file-1>" in html
    assert "<H3 ADD_DATE=\"1710000000\">工作</H3>" in html
    assert '<A HREF="https://example.com" ADD_DATE="1710000001">Example</A>' in html

