# 架构设计

## 产品目标

Chrome Visual Bookmark Management 是一个本地运行的网站工具，用来整理 Chrome 导出的书签 HTML。用户导入 HTML 后，可以通过树状目录和列表视图管理书签，最后导出新的 Chrome 可导入 HTML。

## 技术栈

- 后端：FastAPI
- 存储：SQLite
- 解析：Python 标准库 `html.parser`
- 前端：原生 HTML/CSS/JavaScript
- 测试：pytest

第一版刻意减少依赖，避免一开始就进入复杂前端构建链。

## 数据流

```text
Chrome 导出 HTML
  -> 前端读取文件内容
  -> POST /api/import
  -> ChromeBookmarkParser
  -> BookmarkRepository
  -> SQLite
  -> 前端树状展示和编辑
  -> GET /api/export
  -> ChromeBookmarkExporter
  -> 新 HTML 文件
  -> Chrome 导入
```

## 模块划分

```text
app/
  main.py                  FastAPI 入口
  config.py                项目路径与配置
  database.py              SQLite 连接和初始化
  models/bookmark.py       书签节点数据结构
  parsers/                 Chrome HTML 解析
  exporters/               Chrome HTML 导出
  repositories/            数据库读写
  services/                业务逻辑
  web/                     页面和 API 路由
  static/                  前端资源
```

## 核心模型

所有文件夹和书签都用同一张表表示：

```text
bookmark_nodes
  id
  parent_id
  type: folder | bookmark
  title
  url
  icon
  add_date
  last_modified
  sort_order
  created_at
  updated_at
```

`root` 是虚拟根节点，用户导入的顶层书签目录会作为它的子节点。

## 关键约束

- 不直接读取 Chrome 用户目录，避免权限、锁文件和隐私风险。
- 导出格式遵循 Netscape Bookmark HTML，Chrome 可以直接导入。
- 第一版以单用户本地使用为目标，不设计登录和云同步。

