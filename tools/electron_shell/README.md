# 千星奇域工坊 Electron 壳体

`tools/electron_shell/` 是 `千星奇域工坊` 的渐进式 Electron 主壳目录。它的职责不是重写全部业务，而是先接管高频工作台，让界面改造和性能治理脱离旧壳限制。

当前定位：

- Electron 负责主壳、导航、工作台、Inspector、任务和工具入口
- Python 继续作为业务真源
- 图编辑器已经切到壳内 `/workspace` Web editor，会话、聚焦、检查、保存和发布都留在 Electron 内

## 目标

这套壳体主要解决三类问题：

1. `PyQt` 主程序启动重、切模式重建感强
2. 视觉改造成本高，难以快速大改
3. 需要一个更容易扩展的现代前端工作台

因此当前方案不是全量 Web 一次切换，而是：

- Electron 先接管主壳和高频页
- Python 服务化
- 图编辑器先保留原生窗口
- 等壳体稳定后再考虑 Web 图编辑器

## 技术栈

- `Electron`
- `React`
- `TypeScript`
- `Vite`
- `Zustand`
- `TanStack Query`

本地后端服务：

- `FastAPI`
- `uvicorn`
- `httpx`

## 当前页面

当前路由固定为：

- `/tools`
  工具中枢首页
- `/tools/:toolId`
  工具详情或嵌入式工具页面
- `/workspace`
  节点图工作台

当前页面已经接入：

- 工具中枢
- 节点图工作台
- 图摘要 Inspector
- 图校验摘要
- 发布任务队列
- 壳内图编辑器主入口

## 当前工具入口

当前壳体已统一展示：

- `UI预览`
- `UI拼图`
- `拼贴预览`
- `本地测试`
- `特效预览`

这些工具按接入面分为：

- `embedded`
  直接在壳体中展示
- `external`
  通过系统浏览器打开
- `command`
  当前先给出命令或说明，用于过渡

## 目录结构

```text
tools/electron_shell/
  scripts/
    launch-electron.cjs        Electron 启动包装器
  src/
    main/                      Electron main process
    preload/                   preload bridge
    renderer/                  React renderer
      src/
        components/            导航、顶栏、图卡、任务卡、Inspector 等
        pages/                 ToolHubPage / GraphWorkspacePage
        lib/                   API 与展示 helper
        hooks/                 事件流与状态钩子
        stores/                Zustand stores
        styles.css             当前壳体主题真源
  package.json
  vite.config.ts
  vitest.config.ts
```

## 启动前置

先确保你已经安装：

### Python 依赖

```powershell
pip install fastapi uvicorn httpx
```

### 前端依赖

```powershell
cd tools\electron_shell
npm install
```

## 启动方式

## 开发模式

```powershell
cd tools\electron_shell
npm run dev
```

这个命令会同时启动：

- Vite renderer dev server
- Electron main / preload TypeScript watch build
- Electron 进程
- Python 本地服务

## 本地生产模式

```powershell
cd tools\electron_shell
npm run build
npm run start
```

## 为什么必须用 `npm run dev` / `npm run start`

这不是形式问题，而是当前环境里经常真的会出故障。

项目通过 `scripts/launch-electron.cjs` 启动 Electron。这个脚本会在拉起进程前主动清掉：

- `ELECTRON_RUN_AS_NODE`

如果你直接运行：

```powershell
electron .
```

在一些机器上会导致：

- 窗口不显示
- 进程一闪而过
- 整窗全黑
- Electron 按 Node 模式运行而不是 GUI 模式运行

所以这里的结论很明确：

- 开发时用 `npm run dev`
- 本地生产时用 `npm run build && npm run start`
- 不要绕过 launcher

## 本地服务

Electron 的业务数据不直接硬塞进 preload，而是通过本地 Python 服务提供。

服务入口：

```powershell
python -X utf8 -m app.cli.run_electron_service --root . --log-level info
```

常用接口：

- `GET /health`
- `GET /api/v1/session`
- `POST /api/v1/session/package`
- `POST /api/v1/session/mode`
- `GET /api/v1/resources`
- `GET /api/v1/resources/summary`
- `GET /api/v1/resources/items`
- `GET /api/v1/resources/graphs`
- `POST /api/v1/graphs/{graph_id}/focus`
- `GET /api/v1/graphs/{graph_id}/node-catalog`
- `GET /api/v1/inspectors`
- `GET /api/v1/inspectors/graph`
- `GET /api/v1/validation`
- `GET /api/v1/validation/graph`
- `GET /api/v1/publish`
- `GET /api/v1/publish/jobs`
- `GET /api/v1/publish/jobs/{job_id}`
- `POST /api/v1/publish/jobs`
- `GET /api/v1/monitor`
- `GET /api/v1/tools`
- `POST /api/v1/tools/open`
- `WS /ws/events`

## Shell-Native Graph Editor

当前 Electron 壳不会把 Qt 图编辑器嵌进去，而是通过本地服务启动独立图窗口。

对应 Python 入口：

```text
/workspace -> focus protocol -> GET/PUT /api/v1/graphs/{graph_id}/document
```

这条链路的好处是：

- Electron 首屏不用等待大图形栈初始化
- 图编辑器保持原行为，不必在第一阶段重写
- 工作台和图编辑器可以分离演进

## 发布链路

当前“编译并注入”不会在前端直接做业务逻辑，而是交给 Python 真源处理。

前端只是负责：

- 发起任务
- 展示进度
- 展示日志
- 展示结果

真正的处理链路是：

1. `load_validated_graph_snapshot`
2. `export_to_gsts_ir`
3. `run_compile_inject`
4. `tools/gsts_bridge/run_gsts_bridge.mjs`
5. 输出 `.gia`
6. 按需注入 `.gil`

## 状态管理

当前 renderer 侧的状态职责大致分为：

- `Zustand`
  保存会话级状态，例如当前服务地址、选中图、当前工具、事件缓存
- `TanStack Query`
  请求会话、图列表、工具列表、Inspector、校验、发布任务等服务数据
- `WebSocket event stream`
  接收任务进度、服务准备、图窗口启动和发布日志

## 当前 UI 原则

当前壳体已经按新的展示型工作台方向收口：

- 更鲜艳的橙蓝撞色
- 大卡片工作区
- 强导航轨道
- 右栏摘要与发布任务统一为同一视觉系统

但它仍然遵守这些硬约束：

- 不改后端接口
- 不改路由结构
- 不改 React Query key 语义
- 图编辑主路径固定为 `/workspace` 壳内 editor，不再依赖 companion 协议

## 测试

```powershell
cd tools\electron_shell
npm run typecheck
npm run test
npm run build
```

当前已经有最小壳体视觉 smoke，用于覆盖：

- 导航选中态
- 顶部状态区
- 工具卡
- 图卡
- Inspector
- 发布任务卡

如果你还改了 Python 服务协议，再补跑：

```powershell
python -m pytest tests/runtime/test_electron_shell_service.py
```

## 常见问题

## 1. 启动后全黑

优先排查：

1. 是否直接用了 `electron .`
2. 是否已经 `npm install`
3. 是否已经 `pip install fastapi uvicorn httpx`
4. 是否使用了 `npm run dev` 或 `npm run start`
5. 是否本机环境变量里有 `ELECTRON_RUN_AS_NODE=1`

## 2. 启动后只看到空壳，没有数据

通常是本地 Python 服务没起来。先手动跑：

```powershell
python -X utf8 -m app.cli.run_electron_service --root . --log-level info
```

确认服务正常后，再开 Electron。

## 3. 点击“打开图编辑器”没反应

先确认：

- PyQt 依赖已安装
- 当前图 `graph_id` 有效
- 你使用的是仓库根工作区，不是错误的子目录

## 4. 为什么不直接把图编辑器也放到 Web 里

因为图编辑器是第一阶段里风险最高、代价最大的部分。现在先保留独立原生窗口，是为了先解决壳体性能和工作台体验问题。

## 开发注意事项

- 业务逻辑优先放 Python 服务，不要把真逻辑塞进前端
- preload 只暴露壳能力，不承载业务协议
- 改前端时不要随意改 `/tools`、`/tools/:toolId`、`/workspace`
- 不要绕开 `launch-electron.cjs`

## 一句话启动

```powershell
cd tools\electron_shell
npm run dev
```

如果你是第一次拉项目，先把下面两步补齐：

```powershell
pip install fastapi uvicorn httpx
npm install
```
