# Stitch UI MCP

这个 MCP 是 Ayaya 本地用的 Stitch 握手桥。

它做三件事：

- 先和 Stitch SDK / Stitch MCP 远端做握手诊断，确认 SDK、凭据和远端工具是否可用。
- 把 Ayaya 当前 UI 修改需求整理成适合 Stitch 的生成或编辑 prompt。
- 调用 Stitch 生成、修改、变体化 UI screen，并把 HTML / 截图 URL 或下载产物整理成后续修改 Electron UI 的 handoff。

它不会直接替你改 `tools/electron_shell` 里的 React 代码。推荐流程是：先用 Stitch 出方案，再让 Codex 根据 handoff 和现有代码把方案落到 Electron UI。

## 为什么需要它

Ayaya 现在是双前端阶段：

- Python 仍是业务真源。
- Electron 是新壳体和高频页面入口。
- PyQt companion 仍保留部分图编辑器行为。

直接让 Stitch“随便生成一个漂亮页面”容易偏离项目真实结构。这个 MCP 会把 Ayaya 的架构边界、目标页面、当前文件片段、设计约束和修改目标一起组织成 prompt，让 Stitch 更像是在帮当前项目做 UI 方案，而不是生成一个孤立 Demo。

## 安装

进入 MCP 目录安装 Stitch SDK：

```powershell
cd D:\xiaowang\Ayaya_Miliastra_Editor-main\tools\stitch_ui_mcp
npm install
```

配置 Stitch 凭据。二选一：

```powershell
$env:STITCH_API_KEY="你的 API Key"
```

或者：

```powershell
$env:STITCH_ACCESS_TOKEN="你的 OAuth access token"
$env:GOOGLE_CLOUD_PROJECT="你的 Google Cloud project id"
```

可选环境变量：

- `STITCH_HOST`: 覆盖 Stitch MCP 地址。
- `AYAYA_STITCH_WORKSPACE_ROOT`: 限定本地工作区根目录，默认是 `D:\xiaowang`。

## MCP 客户端配置

```json
{
  "mcpServers": {
    "ayaya-stitch-ui": {
      "command": "node",
      "args": ["tools/stitch_ui_mcp/server.mjs"],
      "cwd": "D:\\xiaowang\\Ayaya_Miliastra_Editor-main",
      "env": {
        "AYAYA_STITCH_WORKSPACE_ROOT": "D:\\xiaowang",
        "STITCH_API_KEY": "你的 API Key"
      }
    }
  }
}
```

如果你不想把 Key 写进配置，可以在启动 MCP 客户端前先在 shell 里设置环境变量。

## 推荐工作流

1. 调 `stitch_handshake`，确认 SDK、凭据和远端工具状态。
2. 调 `make_ui_generation_prompt`，把 UI 需求整理成 Stitch prompt。
3. 调 `stitch_create_project` 创建 Stitch 项目，或复用已有 `projectId`。
4. 调 `stitch_generate_screen` 生成第一版 UI screen。
5. 需要微调时调 `stitch_edit_screen`。
6. 想探索不同方向时调 `stitch_generate_variants`。
7. 调 `stitch_save_screen_assets` 下载 HTML / 截图到 `outputs/stitch_ui_mcp`。
8. 调 `create_ui_patch_handoff` 生成交接说明，再让 Codex 根据 handoff 修改 Electron UI。

## 工具说明

### `stitch_handshake`

检查本地 Node、工作区、Stitch SDK、认证环境和远端工具。

参数：

- `probeRemote`: 是否实际连 Stitch 远端列工具。默认 `false`。

未安装 SDK 或未配置凭据时，这个工具不会崩，而是返回下一步该怎么做。

### `make_ui_generation_prompt`

把用户的 UI 修改需求变成 Stitch prompt。

常用参数：

- `task`: 要生成或修改什么 UI。
- `targetSurface`: 默认 `electron_shell`。
- `route`: 目标页面，比如 `/workspace` 或 `/tools`。
- `currentFiles`: 当前相关文件片段，用来让 Stitch 理解项目现状。
- `styleDirection`: 视觉方向。
- `constraints`: 额外约束。

### `stitch_create_project`

调用 Stitch 创建项目，返回 `projectId`。

### `stitch_generate_screen`

在 Stitch 项目里按 prompt 生成 screen，返回 `screenId`、HTML 下载 URL、截图 URL。

### `stitch_edit_screen`

基于已有 `projectId` 和 `screenId` 修改 screen。

### `stitch_generate_variants`

基于已有 screen 生成多个设计变体。

### `stitch_save_screen_assets`

把 Stitch 的 HTML / 截图 URL 下载到：

```text
D:\xiaowang\outputs\stitch_ui_mcp
```

### `create_ui_patch_handoff`

生成一个本地 handoff 文件，说明：

- Stitch 项目和 screen 是什么。
- HTML / 截图在哪里。
- 目标 Electron UI 文件有哪些。
- 后续 Codex 应该怎么把设计落实到代码。

## 手动冒烟测试

不需要 Stitch 凭据也能测试 MCP 协议和本地握手：

```powershell
cd D:\xiaowang\Ayaya_Miliastra_Editor-main
@'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"manual","version":"0"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"stitch_handshake","arguments":{"probeRemote":false}}}
{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"make_ui_generation_prompt","arguments":{"task":"重做 Ayaya /tools 页面，让它更适合高频工具入口和状态扫描","route":"/tools"}}}
'@ |
  node tools/stitch_ui_mcp/server.mjs
```

配置好 SDK 和凭据后，再把 `probeRemote` 设为 `true`，确认能列到 Stitch 远端工具。

