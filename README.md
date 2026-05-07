# 千星奇域工坊

`千星奇域工坊` 是一个面向《原神》UGC 节点图开发的离线工具链工程。当前仓库同时包含两套前端形态：

- `PyQt6` 旧主程序：功能最完整，包含旧工坊导航、资源页、图编辑器、右侧属性栏、导出中心、校验与任务页。
- `Electron + React + TypeScript` 渐进式新壳体：优先接管主壳、工具中枢、节点图工作台、发布任务与 Inspector，用来缓解启动重、切页重建和 UI 重加载问题。

现阶段的产品名统一为：

- 中文主名：`千星奇域工坊`
- 英文副标：`MILIASTRA WONDERLAND WORKSHOP`
- 交付标识：`Miliastra_Wonderland_Workshop`

代码内部 Python 包名仍保持为 `app`，启动入口兼容保留为 `python -X utf8 -m app`。

## 当前状态

本仓库现在处于“双前端并行、Python 业务真源不变”的阶段。

- 业务真源仍然是 Python：图模型、资源格式、校验、导出写回、`genshin-ts` Adapter、本地测试链路都继续在 Python 侧维护。
- PyQt 仍然是最完整的主程序。
- Electron 是新的主壳体实验线，当前已经接管：
  - 会话与项目作用域切换
  - 模式切换
  - 工具中枢
  - 节点图工作台
  - 图摘要 Inspector
  - 校验概览
  - 发布任务列表与“编译并注入”入口
  - `UI预览 / UI拼图 / 拼贴预览 / 本地测试 / 特效预览` 的统一入口
- 图编辑器已经切到 Electron `/workspace` Web editor，图聚焦、检查、保存和发布都在壳内完成。

如果你只想稳定使用全部功能，优先使用 PyQt 主程序。

如果你想体验新壳体、更快的首屏和更轻的切页，使用 Electron 壳体。

## 你可以用它做什么

- 用 Python 维护节点图逻辑与资源定义
- 对节点图做语义校验、类型校验与结构校验
- 浏览模板库、实体摆放、战斗预设、管理、项目存档、节点图库、校验与任务清单
- 在图编辑器中编辑图、查看右侧属性、执行搜索、自动布局
- 通过 `Ayaya -> genshin-ts` Adapter 把校验后的图导出为 IR JSON
- 调用本地 `genshin-ts` bridge 生成 `.gia`
- 按需把编译结果直接注入到 `.gil`
- 通过 Electron 壳体统一查看图、工具、任务、监控和发布状态

## 核心设计

### 1. Python 仍是业务真源

无论你使用 PyQt 还是 Electron，核心业务都来自 Python 侧：

- 图模型
- 资源索引
- Graph Code
- 语义校验
- 导出链路
- `genshin-ts` 编译与注入
- 本地测试与部分历史工具链

这意味着 UI 可以逐步迁移，但资源格式和引擎行为不会因此被打散。

### 2. 直编直注取代 OCR 执行职责

仓库里仍保留了一些历史 OCR / 自动化执行模块，用于兼容旧代码和研究用途；但新的正式发布链路已经转为：

`已校验图快照 -> IR JSON -> genshin-ts -> .gia -> 可选注入 .gil`

推荐使用这条新链路，不再依赖真实按键模拟来完成发布。

### 3. Electron 是渐进式迁移，不是一次性重写

这轮迁移不是“把整个 PyQt 一夜之间改成 Web”，而是：

1. Electron 先接管主壳和高频页
2. Python 服务抽成统一 HTTP / WS 真源
3. 图编辑器暂时保留为独立 PyQt 窗口
4. 等主壳稳定后，再考虑 Web 图编辑器

这样做的好处是：

- 首屏更快
- 切页不需要整页重建
- UI 大改更容易
- 最复杂的 Qt 图形栈不用在第一阶段硬迁

## 总体架构

```text
Python Graph Code / Resource Definitions
        |
        v
engine + plugins
  - graph model
  - type system
  - semantic validation
  - resource index
        |
        +----------------------------+
        |                            |
        v                            v
PyQt6 主程序                         Electron 主壳
  - 旧工坊导航                        - React 单页工作台
  - 资源页                            - 工具中枢
  - 图编辑器                          - 节点图工作台
  - 右侧属性栏                        - Inspector / 发布任务
  - 导出中心                          - 工具入口聚合
        |                            |
        +-------------+--------------+
                      |
                      v
       Python Electron Shell Service
         - FastAPI HTTP API
         - WebSocket events
         - shell-native graph focus
         - publish jobs
                      |
                      v
      Ayaya -> genshin-ts Adapter / Node bridge
         - export_to_gsts_ir
         - run_compile_inject
         - run_gsts_bridge.mjs
```

## 目录结构

```text
app/
  adapters/gsts/                 Ayaya -> genshin-ts 适配层
  cli/                           启动入口、图工具、Electron 服务、图窗口
  runtime/services/electron_shell
                                 Electron 本地服务
  ui/                            PyQt6 主程序、图编辑器、右栏、工具页

engine/                          图模型、校验、资源与类型系统
plugins/                         节点注册与插件
private_extensions/              扩展工具链，含 ugc_file_tools
tests/                           Python 自动化测试
tools/
  electron_shell/                Electron 主壳
  gsts_bridge/                   本地 Node bridge
README.md
```

## 环境要求

### 操作系统

- Windows 10 / 11

当前项目主要按 Windows 桌面环境开发和验证。

### Python

- 推荐 `Python 3.10`
- 兼容目标建议：`3.10 - 3.12`

### Node.js

- 推荐 `Node.js 20+`

Node.js 主要用于两部分：

- `tools/gsts_bridge` 的本地 `genshin-ts` 编译桥
- `tools/electron_shell` 的 Electron 前端壳体

## 安装

### 1. 克隆仓库

```powershell
git clone <your-repo-url>
cd Ayaya_Miliastra_Editor-main
```

说明：

- 代码内的品牌与更新配置已经切到 `Miliastra_Wonderland_Workshop`
- 如果远端仓库还没真实改名，以你当前实际克隆地址为准

### 2. 创建虚拟环境

```powershell
python -m venv .venv
.venv\Scripts\activate
```

### 3. 安装 Python 依赖

```powershell
pip install -r requirements.txt -c constraints.txt
```

如果你要跑测试：

```powershell
pip install -r requirements-dev.txt -c constraints.txt
```

### 4. 安装 Electron 服务依赖

如果你要使用 Electron 壳体，还需要确保 Python 环境里有本地服务依赖：

```powershell
pip install fastapi uvicorn httpx
```

### 5. 安装 `genshin-ts` bridge 依赖

如果你要使用“编译并注入”：

```powershell
cd tools\gsts_bridge
npm install
cd ..\..
```

### 6. 安装 Electron 前端依赖

如果你要使用 Electron 壳体：

```powershell
cd tools\electron_shell
npm install
cd ..\..
```

## 启动方式

## A. 启动 PyQt 主程序

这是当前最完整的正式入口。

```powershell
python -X utf8 -m app
```

如果需要 debug 包装入口：

```powershell
python -X utf8 run_app_debug.py
```

适用场景：

- 需要全部旧工坊页面
- 需要完整图编辑与右侧属性编辑
- 需要旧资源页、导出中心与历史兼容功能

## B. 启动 Electron 新壳体

Electron 现在是新的主壳体实验线，推荐通过 `npm scripts` 启动，不要直接手敲 `electron .`。

### 开发模式

```powershell
cd tools\electron_shell
npm run dev
```

这个命令会同时启动：

- Vite renderer dev server
- Electron main / preload TypeScript build watch
- Electron 进程
- Python 本地服务

### 本地生产模式

```powershell
cd tools\electron_shell
npm run build
npm run start
```

说明：

- `npm run start` 会通过 `scripts/launch-electron.cjs` 启动 Electron
- 这个 launcher 会自动清掉 `ELECTRON_RUN_AS_NODE`
- 如果你的机器全局设置过 `ELECTRON_RUN_AS_NODE=1`，也应该优先走这两个脚本
- 不建议直接执行 `electron .`，否则很容易出现壳体不显示、直接退出或整窗全黑

## C. 单独启动 Electron 本地服务

如果你要单独调试服务，不带 Electron 窗口：

```powershell
python -X utf8 -m app.cli.run_electron_service --root . --log-level info
```

可选参数：

- `--host`
- `--port`
- `--ready-file`
- `--log-level`

服务启动后默认提供：

- `GET /health`
- `GET /api/v1/session`
- `GET /api/v1/resources`
- `GET /api/v1/inspectors`
- `GET /api/v1/validation`
- `GET /api/v1/publish`
- `GET /api/v1/monitor`
- `GET /api/v1/tools`
- `WS /ws/events`

## D. 壳内图编辑器入口

Electron 图编辑主路径已经固定为 `/workspace` 壳内 editor：

```text
/workspace -> focus protocol -> document / validation / node catalog APIs
```

常见参数：

- `--graph-id` 必填
- `--package-id` 可选
- `--read-only`
- `--focus-node-id`
- `--source-mode`

## Electron 当前路由

当前 Electron 壳体保持很小的稳定路由面：

- `/tools`
  工具中枢首页，显示精选工具卡、分组卡和工具说明
- `/tools/:toolId`
  某个工具的嵌入式详情视图或说明面板
- `/workspace`
  节点图工作台，显示图卡、摘要、Inspector 和发布任务

当前这套路由是稳定约束，UI 可以大改，但不随意改路由拓扑。

## Electron 当前已接入能力

### 工具中枢

当前工具中枢已经显式聚合以下入口：

- `UI预览`
- `UI拼图`
- `拼贴预览`
- `本地测试`
- `特效预览`

这些工具根据接入方式分为三类：

- `embedded`
  直接在 Electron 工作台中承载
- `external`
  通过系统浏览器打开
- `command`
  当前先给出命令或说明，作为过渡方案

### 节点图工作台

当前工作台已经包含：

- 图列表
- 图卡摘要
- 图 Inspector
- 图校验概览
- 发布任务队列
- `打开图`
- `编译并注入`

### 发布链路

Electron 中点击“编译并注入”后，实际调用的仍然是 Python 侧发布链路：

1. 加载已校验图快照
2. 导出 `gsts.ir.json`
3. 调用本地 Node bridge
4. 编译 `.gia`
5. 如提供目标 `.gil`，继续注入
6. 结果和日志通过事件流回传到 Electron

## Ayaya -> genshin-ts 适配链路

关键模块在 `app/adapters/gsts/`。

### 核心接口

- `export_to_gsts_ir(node_graph)`
  接收已校验的图快照，导出 IR JSON
- `run_compile_inject(request, on_event=None)`
  调用 Node bridge，完成编译与注入
- `inject_to_game.py`
  根目录 CLI 包装入口

### 推荐链路

```text
ValidatedGraphSnapshot
    -> export_to_gsts_ir(...)
    -> run_gsts_bridge.mjs
    -> .gia
    -> optional .gil inject
```

### CLI 示例

查看帮助：

```powershell
python inject_to_game.py --help
```

仅编译：

```powershell
python inject_to_game.py --graph-id <graph_id> --mode compile
```

编译并注入：

```powershell
python inject_to_game.py --graph-id <graph_id> --gil <path-to-target.gil> --mode compile-inject
```

说明：

- 如果没有传 `--gil`，链路会自动退化为仅编译 `.gia`
- 运行时会调用 `tools/gsts_bridge/run_gsts_bridge.mjs`
- 运行环境必须能找到 `node`

## 推荐开发工作流

### 1. 先写图和资源

使用 Graph Code 或现有资源页维护图与资源。

### 2. 先做校验

单文件校验：

```powershell
python -X utf8 -m app.cli.graph_tools validate-file <path>
```

全量图校验：

```powershell
python -X utf8 -m app.cli.graph_tools validate-graphs --all
```

项目级校验：

```powershell
python -X utf8 -m app.cli.graph_tools validate-project
```

### 3. 选择前端壳体

- 要全功能：用 `PyQt`
- 要新工作台体验：用 `Electron`

### 4. 发布

- 在 PyQt 图编辑器或导出中心使用“编译并注入”
- 或通过 `inject_to_game.py` 直接走 CLI

## 测试

### Python

核心测试：

```powershell
python -m pytest tests/common tests/resources tests/local_sim tests/graph
```

Electron 服务相关：

```powershell
python -m pytest tests/runtime/test_electron_shell_service.py
```

### Electron

```powershell
cd tools\electron_shell
npm run typecheck
npm run test
npm run build
```

## 常见问题

## 1. Electron 壳体启动后全黑

先按下面顺序排查：

1. 确认你不是直接运行 `electron .`
2. 使用 `npm run dev` 或 `npm run start`
3. 确认已经安装：
   - `npm install`
   - `pip install fastapi uvicorn httpx`
4. 确认 `tools/electron_shell/scripts/launch-electron.cjs` 没被绕过
5. 确认本机全局 `ELECTRON_RUN_AS_NODE=1` 时，仍然通过脚本启动

## 2. Electron 壳体启动失败或一闪而过

常见原因：

- Electron 前端依赖没装
- Python 本地服务依赖没装
- `npm run build` 没先执行，直接 `npm run start`
- 端口被占用
- 工作区路径解析异常

建议先手动验证：

```powershell
python -X utf8 -m app.cli.run_electron_service --root . --log-level info
```

如果服务能正常启动，再去跑：

```powershell
cd tools\electron_shell
npm run dev
```

## 3. “编译并注入”报找不到 Node.js

请安装 `Node.js 20+`，并确保 `node` 在 `PATH` 中可见。

## 4. “编译并注入”没有注入，只生成了 `.gia`

这是正常降级行为。通常是：

- 没有传目标 `.gil`
- 运行模式选择的是 `compile`

## 5. Electron 里为什么不能直接编辑图

这条限制已经解除。Electron 现在内置 `/workspace` Web editor，并通过 focus/document APIs 维持图编辑主路径。

## 6. 当前仓库名为什么和产品名不一致

因为代码已经按新品牌 `Miliastra_Wonderland_Workshop` 收口，但你的本地目录、远端 fork 或旧仓库路径可能还没有完成同步改名。这不影响本地运行。

## 迁移路线

当前迁移路线固定为：

1. Python 服务化
2. Electron 接管主壳与高频页
3. 图编辑器切到壳内 `/workspace` Web editor
4. 工具页继续并入 Electron
5. 后续再单独立项做 Web 图编辑器

## 说明

- 当前仓库里仍保留大量历史能力和兼容逻辑
- 这次迁移优先解决的是“重加载、重建感和 UI 大改成本”
- 不是一次性废弃 PyQt

如果你只是想马上开工，直接看这三条：

```powershell
# 1. 旧主程序
python -X utf8 -m app

# 2. Electron 开发壳
cd tools\electron_shell
npm run dev

# 3. Electron 本地生产模式
cd tools\electron_shell
npm run build
npm run start
```
