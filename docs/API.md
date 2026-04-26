# API 设计

## 页面

- `GET /`：管理首页。

## API

- `POST /api/import`：导入 Chrome 书签 HTML。
- `GET /api/tree`：获取完整书签树。
- `GET /api/folders/{folder_id}/children`：获取文件夹子节点。
- `POST /api/folders`：创建文件夹。
- `PATCH /api/folders/{node_id}`：更新文件夹。
- `POST /api/bookmarks`：创建书签。
- `PATCH /api/bookmarks/{node_id}`：更新书签。
- `DELETE /api/nodes/{node_id}`：删除节点。
- `POST /api/nodes/{node_id}/move`：移动节点。
- `POST /api/nodes/reorder`：同级排序。
- `GET /api/search?q=keyword`：搜索书签和文件夹。
- `GET /api/export`：导出 Chrome 可导入 HTML。

