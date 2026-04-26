const state = {
  tree: null,
  currentFolderId: "root",
  expandedFolderIds: new Set(["root"]),
  draggedNodeId: null,
  searchTimer: null,
  isResizingSidebar: false,
};

const els = {
  workspace: document.querySelector(".workspace"),
  sidebar: document.querySelector(".sidebar"),
  importFile: document.querySelector("#importFile"),
  folderTree: document.querySelector("#folderTree"),
  sidebarResizer: document.querySelector("#sidebarResizer"),
  contentList: document.querySelector("#contentList"),
  currentTitle: document.querySelector("#currentTitle"),
  crumbs: document.querySelector("#crumbs"),
  searchInput: document.querySelector("#searchInput"),
  status: document.querySelector("#status"),
  newRootFolderBtn: document.querySelector("#newRootFolderBtn"),
  currentFolderEditBtn: document.querySelector("#currentFolderEditBtn"),
  currentFolderDeleteBtn: document.querySelector("#currentFolderDeleteBtn"),
  newFolderBtn: document.querySelector("#newFolderBtn"),
  newBookmarkBtn: document.querySelector("#newBookmarkBtn"),
  dialog: document.querySelector("#nodeDialog"),
  form: document.querySelector("#nodeForm"),
  dialogTitle: document.querySelector("#dialogTitle"),
  dialogMode: document.querySelector("#dialogMode"),
  dialogNodeId: document.querySelector("#dialogNodeId"),
  dialogTitleInput: document.querySelector("#dialogTitleInput"),
  dialogUrlInput: document.querySelector("#dialogUrlInput"),
  urlField: document.querySelector("#urlField"),
  dialogCloseBtn: document.querySelector("#dialogCloseBtn"),
  dialogCancelBtn: document.querySelector("#dialogCancelBtn"),
};

document.addEventListener("DOMContentLoaded", init);

async function init() {
  bindEvents();
  restoreSidebarWidth();
  await refreshTree();
}

function bindEvents() {
  els.importFile.addEventListener("change", importFile);
  els.newRootFolderBtn.addEventListener("click", () => openFolderDialog({ parentId: "root" }));
  els.currentFolderEditBtn.addEventListener("click", editCurrentFolder);
  els.currentFolderDeleteBtn.addEventListener("click", deleteCurrentFolder);
  els.newFolderBtn.addEventListener("click", () => openFolderDialog({ parentId: state.currentFolderId }));
  els.newBookmarkBtn.addEventListener("click", () => openBookmarkDialog({ parentId: state.currentFolderId }));
  els.dialogCloseBtn.addEventListener("click", closeDialog);
  els.dialogCancelBtn.addEventListener("click", closeDialog);
  els.form.addEventListener("submit", submitDialog);
  bindSidebarResize();
  els.searchInput.addEventListener("input", () => {
    clearTimeout(state.searchTimer);
    state.searchTimer = setTimeout(handleSearch, 220);
  });
}

function closeDialog() {
  els.form.reset();
  els.dialog.close();
}

function bindSidebarResize() {
  if (!els.sidebarResizer || !els.workspace) return;

  els.sidebarResizer.addEventListener("pointerdown", (event) => {
    event.preventDefault();
    els.sidebarResizer.setPointerCapture?.(event.pointerId);
    state.isResizingSidebar = true;
    document.body.classList.add("resizing-sidebar");
    document.addEventListener("pointermove", resizeSidebarFromPointer);
    document.addEventListener("pointerup", stopSidebarResize);
    document.addEventListener("pointercancel", stopSidebarResize);
  });

  els.sidebarResizer.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    event.preventDefault();
    const delta = event.key === "ArrowLeft" ? -24 : 24;
    setSidebarWidth(getSidebarWidth() + delta);
  });

  els.sidebarResizer.addEventListener("dblclick", () => {
    localStorage.removeItem("bookmarkSidebarWidth");
    els.workspace.style.removeProperty("--sidebar-width");
  });
}

function resizeSidebarFromPointer(event) {
  if (!state.isResizingSidebar) return;
  setSidebarWidth(event.clientX);
}

function stopSidebarResize() {
  state.isResizingSidebar = false;
  document.body.classList.remove("resizing-sidebar");
  document.removeEventListener("pointermove", resizeSidebarFromPointer);
  document.removeEventListener("pointerup", stopSidebarResize);
  document.removeEventListener("pointercancel", stopSidebarResize);
}

function restoreSidebarWidth() {
  const savedWidth = Number(localStorage.getItem("bookmarkSidebarWidth"));
  if (Number.isFinite(savedWidth) && savedWidth > 0) {
    setSidebarWidth(savedWidth);
  }
}

function getSidebarWidth() {
  return Math.round(els.sidebar?.getBoundingClientRect().width || 300);
}

function setSidebarWidth(width) {
  if (!els.workspace) return;
  const minWidth = 180;
  const maxWidth = Math.max(minWidth, Math.min(620, window.innerWidth - 280));
  const nextWidth = Math.min(Math.max(width, minWidth), maxWidth);
  els.workspace.style.setProperty("--sidebar-width", `${nextWidth}px`);
  localStorage.setItem("bookmarkSidebarWidth", String(nextWidth));
}

async function refreshTree() {
  state.tree = await api("/api/tree");
  if (!findNode(state.currentFolderId)) {
    state.currentFolderId = "root";
  }
  expandPathTo(state.currentFolderId);
  renderTree();
  renderCurrentFolder();
}

async function importFile(event) {
  const file = event.target.files[0];
  if (!file) return;

  try {
    showStatus("正在导入...");
    const content = await file.text();
    const result = await api("/api/import", {
      method: "POST",
      body: JSON.stringify({ filename: file.name, content }),
    });
    state.tree = result.tree;
    state.currentFolderId = "root";
    state.expandedFolderIds = new Set(["root"]);
    els.searchInput.value = "";
    renderTree();
    renderCurrentFolder();
    showStatus(`导入成功：${result.folder_count} 个文件夹，${result.bookmark_count} 个书签。`);
  } catch (error) {
    showStatus(error.message, true);
  } finally {
    event.target.value = "";
  }
}

function renderTree() {
  els.folderTree.innerHTML = "";
  if (!state.tree) return;

  els.folderTree.append(createTreeRow(state.tree));

  const childrenWrap = document.createElement("div");
  childrenWrap.className = "tree-children";
  for (const child of getFolderChildren(state.tree)) {
    childrenWrap.append(renderTreeNode(child));
  }
  els.folderTree.append(childrenWrap);
}

function renderTreeNode(node) {
  const wrap = document.createElement("div");
  wrap.className = "tree-branch";
  wrap.append(createTreeRow(node));

  const folders = getFolderChildren(node);
  if (folders.length && state.expandedFolderIds.has(node.id)) {
    const children = document.createElement("div");
    children.className = "tree-children";
    for (const folder of folders) {
      children.append(renderTreeNode(folder));
    }
    wrap.append(children);
  }

  return wrap;
}

function createTreeRow(node) {
  const row = document.createElement("div");
  row.className = "tree-row";
  row.dataset.nodeId = node.id;

  const childFolders = getFolderChildren(node);
  const hasChildFolders = childFolders.length > 0;
  const isExpanded = node.id === "root" || state.expandedFolderIds.has(node.id);
  const canToggle = node.id !== "root" && hasChildFolders;

  const toggle = document.createElement("button");
  toggle.className = `tree-toggle ${canToggle ? "" : "empty"}`.trim();
  toggle.type = "button";
  toggle.title = canToggle ? (isExpanded ? "收起文件夹" : "展开文件夹") : "";
  toggle.setAttribute("aria-label", canToggle ? toggle.title : "无子文件夹");
  toggle.setAttribute("aria-expanded", String(isExpanded));
  toggle.textContent = canToggle ? (isExpanded ? "▾" : "▸") : "";
  toggle.disabled = !canToggle;
  toggle.addEventListener("click", (event) => {
    event.stopPropagation();
    if (!canToggle) return;
    toggleFolder(node.id);
  });
  row.append(toggle);

  const button = document.createElement("button");
  const manageable = node.id !== "root";
  button.className = [
    "tree-node",
    manageable ? "tree-node-manageable" : "",
    node.id === state.currentFolderId ? "active" : "",
  ].filter(Boolean).join(" ");
  button.dataset.nodeId = node.id;
  button.innerHTML = `<span>${escapeHtml(node.title)}</span><span class="count">${countBookmarks(node)}</span>`;
  button.addEventListener("click", () => {
    state.currentFolderId = node.id;
    expandPathTo(node.id);
    els.searchInput.value = "";
    renderTree();
    renderCurrentFolder();
  });
  button.addEventListener("dragover", (event) => {
    event.preventDefault();
    button.classList.add("drop-target");
  });
  button.addEventListener("dragleave", () => button.classList.remove("drop-target"));
  button.addEventListener("drop", async (event) => {
    event.preventDefault();
    button.classList.remove("drop-target");
    if (state.draggedNodeId && state.draggedNodeId !== node.id) {
      await moveNode(state.draggedNodeId, node.id);
    }
  });
  row.append(button);

  if (manageable) {
    const actions = document.createElement("div");
    actions.className = "tree-actions";

    const editButton = document.createElement("button");
    editButton.className = "tree-action-button";
    editButton.type = "button";
    editButton.title = "编辑文件夹";
    editButton.textContent = "改";
    editButton.addEventListener("click", (event) => {
      event.stopPropagation();
      openFolderDialog({ node });
    });

    const deleteButton = document.createElement("button");
    deleteButton.className = "tree-action-button danger";
    deleteButton.type = "button";
    deleteButton.title = "删除文件夹";
    deleteButton.textContent = "删";
    deleteButton.addEventListener("click", (event) => {
      event.stopPropagation();
      deleteNode(node);
    });

    actions.append(editButton, deleteButton);
    row.append(actions);
  }

  return row;
}

function getFolderChildren(node) {
  return (node.children || []).filter((child) => child.type === "folder");
}

function toggleFolder(nodeId) {
  if (state.expandedFolderIds.has(nodeId)) {
    state.expandedFolderIds.delete(nodeId);
  } else {
    state.expandedFolderIds.add(nodeId);
  }
  renderTree();
}

function expandPathTo(nodeId) {
  if (!state.tree) return;
  const path = getPath(nodeId);
  state.expandedFolderIds.add("root");
  for (const node of path) {
    if (node.type === "folder") {
      state.expandedFolderIds.add(node.id);
    }
  }
}

function renderCurrentFolder() {
  const folder = findNode(state.currentFolderId) || state.tree;
  syncCurrentFolderActions(folder);
  els.currentTitle.textContent = folder.title;
  els.crumbs.textContent = getPath(folder.id).map((node) => node.title).join(" / ") || "全部书签";
  els.contentList.innerHTML = "";

  if (!folder.children.length) {
    els.contentList.innerHTML = `<div class="empty-state">当前文件夹为空。</div>`;
    return;
  }

  for (const child of folder.children) {
    els.contentList.append(renderNodeRow(child));
  }
}

function syncCurrentFolderActions(folder) {
  const canManage = Boolean(folder && folder.id !== "root");
  els.currentFolderEditBtn.hidden = !canManage;
  els.currentFolderDeleteBtn.hidden = !canManage;
}

function editCurrentFolder() {
  const folder = findNode(state.currentFolderId);
  if (!folder || folder.id === "root") return;
  openFolderDialog({ node: folder });
}

function deleteCurrentFolder() {
  const folder = findNode(state.currentFolderId);
  if (!folder || folder.id === "root") return;
  deleteNode(folder);
}

function renderNodeRow(node, options = {}) {
  const row = document.createElement("article");
  row.className = "node-row";
  row.draggable = true;
  row.dataset.nodeId = node.id;

  row.addEventListener("dragstart", () => {
    state.draggedNodeId = node.id;
    row.classList.add("dragging");
  });
  row.addEventListener("dragend", () => {
    state.draggedNodeId = null;
    row.classList.remove("dragging");
  });
  row.addEventListener("dragover", (event) => {
    event.preventDefault();
    row.classList.add("drop-target");
  });
  row.addEventListener("dragleave", () => row.classList.remove("drop-target"));
  row.addEventListener("drop", async (event) => {
    event.preventDefault();
    row.classList.remove("drop-target");
    if (!state.draggedNodeId || state.draggedNodeId === node.id) return;
    await reorderAround(state.draggedNodeId, node.id);
  });

  const icon = node.type === "folder" ? "F" : "L";
  const subtitle = options.path
    ? `<span class="node-path">${escapeHtml(options.path)}</span>`
    : node.type === "bookmark" && node.url
      ? `<a class="node-url" href="${escapeAttr(node.url)}" target="_blank" rel="noreferrer">${escapeHtml(node.url)}</a>`
      : `<span class="node-url">${node.children.length} 项</span>`;

  row.innerHTML = `
    <div class="node-icon ${node.type}">${icon}</div>
    <div class="node-main">
      <p class="node-title">${escapeHtml(node.title)}</p>
      ${subtitle}
    </div>
    <div class="row-actions">
      ${node.type === "folder" ? '<button class="small-button" data-action="open">打开</button>' : ""}
      <button class="small-button" data-action="edit">编辑</button>
      <button class="small-button danger" data-action="delete">删除</button>
    </div>
  `;

  row.querySelector('[data-action="open"]')?.addEventListener("click", () => {
    state.currentFolderId = node.id;
    els.searchInput.value = "";
    renderTree();
    renderCurrentFolder();
  });
  row.querySelector('[data-action="edit"]').addEventListener("click", () => {
    if (node.type === "folder") openFolderDialog({ node });
    else openBookmarkDialog({ node });
  });
  row.querySelector('[data-action="delete"]').addEventListener("click", () => deleteNode(node));

  return row;
}

async function reorderAround(draggedId, targetId) {
  const folder = findNode(state.currentFolderId);
  if (!folder) return;

  const ids = folder.children.map((child) => child.id);
  const draggedIndex = ids.indexOf(draggedId);
  const targetIndex = ids.indexOf(targetId);
  if (draggedIndex === -1 || targetIndex === -1) {
    const target = findNode(targetId);
    if (target?.type === "folder") {
      await moveNode(draggedId, target.id);
    }
    return;
  }

  ids.splice(draggedIndex, 1);
  ids.splice(targetIndex, 0, draggedId);
  await api("/api/nodes/reorder", {
    method: "POST",
    body: JSON.stringify({ parent_id: state.currentFolderId, ordered_ids: ids }),
  });
  await refreshTree();
}

async function moveNode(nodeId, parentId) {
  try {
    await api(`/api/nodes/${nodeId}/move`, {
      method: "POST",
      body: JSON.stringify({ parent_id: parentId }),
    });
    state.currentFolderId = parentId;
    await refreshTree();
  } catch (error) {
    showStatus(error.message, true);
  }
}

function openFolderDialog({ parentId, node } = {}) {
  els.dialogMode.value = "folder";
  els.dialogNodeId.value = node?.id || "";
  els.dialogTitle.textContent = node ? "编辑文件夹" : "新建文件夹";
  els.dialogTitleInput.value = node?.title || "";
  els.dialogTitleInput.dataset.parentId = parentId || node?.parent_id || state.currentFolderId;
  els.urlField.hidden = true;
  els.dialogUrlInput.required = false;
  els.dialogUrlInput.value = "";
  els.dialog.showModal();
  els.dialogTitleInput.focus();
}

function openBookmarkDialog({ parentId, node } = {}) {
  els.dialogMode.value = "bookmark";
  els.dialogNodeId.value = node?.id || "";
  els.dialogTitle.textContent = node ? "编辑书签" : "新建书签";
  els.dialogTitleInput.value = node?.title || "";
  els.dialogUrlInput.value = node?.url || "";
  els.dialogTitleInput.dataset.parentId = parentId || node?.parent_id || state.currentFolderId;
  els.urlField.hidden = false;
  els.dialogUrlInput.required = true;
  els.dialog.showModal();
  els.dialogTitleInput.focus();
}

async function submitDialog(event) {
  event.preventDefault();
  const mode = els.dialogMode.value;
  const nodeId = els.dialogNodeId.value;
  const parentId = els.dialogTitleInput.dataset.parentId || state.currentFolderId;
  const payload = {
    parent_id: parentId,
    title: els.dialogTitleInput.value,
  };

  if (mode === "bookmark") {
    payload.url = els.dialogUrlInput.value;
  }

  const path = mode === "folder" ? "folders" : "bookmarks";
  const url = nodeId ? `/api/${path}/${nodeId}` : `/api/${path}`;
  const method = nodeId ? "PATCH" : "POST";

  try {
    await api(url, { method, body: JSON.stringify(payload) });
    els.dialog.close();
    await refreshTree();
  } catch (error) {
    showStatus(error.message, true);
  }
}

async function deleteNode(node) {
  const message = node.type === "folder"
    ? `删除文件夹“${node.title}”及其中所有内容？`
    : `删除书签“${node.title}”？`;
  if (!confirm(message)) return;

  try {
    const shouldSelectParent = node.type === "folder" && Boolean(findNode(state.currentFolderId, node));
    await api(`/api/nodes/${node.id}`, { method: "DELETE" });
    if (shouldSelectParent || state.currentFolderId === node.id) {
      state.currentFolderId = node.parent_id || "root";
    }
    await refreshTree();
  } catch (error) {
    showStatus(error.message, true);
  }
}

async function handleSearch() {
  const q = els.searchInput.value.trim();
  if (!q) {
    renderCurrentFolder();
    return;
  }

  syncCurrentFolderActions(null);
  const results = await api(`/api/search?q=${encodeURIComponent(q)}`);
  els.currentTitle.textContent = "搜索结果";
  els.crumbs.textContent = `${results.length} 个匹配项`;
  els.contentList.innerHTML = "";

  if (!results.length) {
    els.contentList.innerHTML = `<div class="empty-state">没有匹配结果。</div>`;
    return;
  }

  for (const result of results) {
    const path = result.path.map((node) => node.title).join(" / ");
    els.contentList.append(renderNodeRow(result, { path }));
  }
}

async function api(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  if (!response.ok) {
    let message = `请求失败：${response.status}`;
    try {
      const payload = await response.json();
      message = payload.detail || message;
    } catch {
      // Keep the generic message when the response is not JSON.
    }
    throw new Error(message);
  }

  if (response.status === 204) return null;
  return response.json();
}

function findNode(id, node = state.tree) {
  if (!node) return null;
  if (node.id === id) return node;
  for (const child of node.children || []) {
    const found = findNode(id, child);
    if (found) return found;
  }
  return null;
}

function getPath(id, node = state.tree, trail = []) {
  if (!node) return [];
  const nextTrail = node.id === "root" ? trail : [...trail, node];
  if (node.id === id) return nextTrail;
  for (const child of node.children || []) {
    const found = getPath(id, child, nextTrail);
    if (found.length) return found;
  }
  return [];
}

function countBookmarks(node) {
  if (node.type === "bookmark") return 1;
  return (node.children || []).reduce((sum, child) => sum + countBookmarks(child), 0);
}

function showStatus(message, isError = false) {
  els.status.hidden = false;
  els.status.textContent = message;
  els.status.style.color = isError ? "var(--danger)" : "var(--primary-strong)";
  clearTimeout(showStatus.timer);
  showStatus.timer = setTimeout(() => {
    els.status.hidden = true;
  }, 4200);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function escapeAttr(value) {
  return escapeHtml(value);
}
