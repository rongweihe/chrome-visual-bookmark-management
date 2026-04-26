# Chrome Visual Bookmark Management

本项目是一个本地优先的 Chrome 书签管理网站。它读取 Chrome 导出的书签 HTML，把书签解析成可视化目录树，支持新增、编辑、删除、移动，再导出新的 Chrome 可导入 HTML。

## 第一步：需要做什么

先从 Chrome 导出一份书签文件：

1. 打开 Chrome。
2. 进入 `书签管理器`。
3. 点击右上角更多菜单。
4. 选择 `导出书签`。
5. 保存得到的 `.html` 文件。

然后启动本项目，把这个 HTML 上传进来即可。

## 第二步：如何让整理后的书签在 Chrome 中全量生效

Chrome 手动导入书签 HTML 时，通常不会覆盖原有书签，而是追加到一个类似 `已导入` 或 `Imported` 的文件夹中。这是 Chrome 的默认导入策略，不是本项目导出格式错误。

### 推荐方式：先清空，再导入

这是最稳妥的全量替换方式：

1. 在 Chrome 里先执行一次 `导出书签`，保存一份原始备份。
2. 打开 Chrome `书签管理器`。
3. 手动删除旧的书签和旧文件夹。
4. 导入本项目导出的 `bookmarks_export.html`。
5. 如果 Chrome 仍然生成了 `已导入` 文件夹，把其中内容移动到你想要的位置，再删除空的 `已导入` 文件夹。

### 高级方式：替换 Chrome 本地 Bookmarks 文件

Chrome 本地真正使用的不是 HTML 文件，而是一个名为 `Bookmarks` 的 JSON 文件。直接替换这个文件可以做到真正意义上的本地全量替换，但风险更高。

常见位置：

```text
macOS:
~/Library/Application Support/Google/Chrome/Default/Bookmarks
~/Library/Application Support/Google/Chrome/Profile 1/Bookmarks

Windows:
%LOCALAPPDATA%\Google\Chrome\User Data\Default\Bookmarks

Linux:
~/.config/google-chrome/Default/Bookmarks
```

操作原则：

1. 完全退出 Chrome。
2. 备份原始 `Bookmarks` 和 `Bookmarks.bak` 文件。
3. 用新的 Chrome `Bookmarks` JSON 文件替换原文件。
4. 重新打开 Chrome 检查书签。

注意：本项目当前导出的是 Chrome 可导入的 HTML，不是 Chrome 本地 `Bookmarks` JSON 文件，所以不能把 `bookmarks_export.html` 直接改名成 `Bookmarks` 后覆盖本地文件。后续可以增加 `导出 Chrome 本地 JSON` 功能，专门支持这种全量替换流程。

## 快速启动

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python3 -m uvicorn app.main:app --reload
```

打开：

```text
http://127.0.0.1:8000
```

## 当前功能

- 导入 Chrome 导出的书签 HTML。
- 自动解析文件夹和书签层级。
- 左侧展示文件夹树。
- 右侧展示当前文件夹内容。
- 新增、编辑、删除文件夹。
- 新增、编辑、删除书签。
- 移动书签到其他文件夹。
- 搜索标题和 URL。
- 导出新的 Chrome 书签 HTML。

## 数据存储

默认 SQLite 数据库位置：

```text
data/bookmarks.sqlite3
```

项目不会读取 Chrome 本地配置文件，只处理你主动上传的导出文件。

## 效果如下
![preview](data/preview.png)
