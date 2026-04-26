# Chrome 书签 HTML 格式

Chrome 导出的书签文件通常使用 Netscape Bookmark HTML 格式。

常见结构：

```html
<!DOCTYPE NETSCAPE-Bookmark-file-1>
<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">
<TITLE>Bookmarks</TITLE>
<H1>Bookmarks</H1>
<DL><p>
  <DT><H3 ADD_DATE="1710000000" LAST_MODIFIED="1710000000">工作</H3>
  <DL><p>
    <DT><A HREF="https://example.com" ADD_DATE="1710000001">Example</A>
  </DL><p>
</DL><p>
```

本项目识别规则：

- `H3` 表示文件夹。
- `A` 表示书签。
- `DL` 表示文件夹下的子列表。
- `A` 的 `HREF` 是书签 URL。
- `ADD_DATE`、`LAST_MODIFIED`、`ICON` 会尽量保留。

