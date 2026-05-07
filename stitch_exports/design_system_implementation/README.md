# Stitch 设计产物说明

本目录保存 Stitch 项目 `Design System Implementation`
（项目 ID：`2997349961311673925`）导出的 5 个屏幕截图和 HTML 代码。

这些文件的用途是作为重做 Electron 前端 UI 的视觉和结构参考。它们不是最终业务代码，也不应该直接替换 Python 侧业务逻辑。实际落地时应把布局、配色、密度、状态表达和组件结构迁移到 `tools/electron_shell` 的 React + TypeScript 代码中。

## 屏幕清单

| Stitch 屏幕 | Screen ID | 本地目录 | 对应前端区域 |
| --- | --- | --- | --- |
| Blueprint Editor (/workspace) | `1178d7b21aaf4a329e95e030f00992bd` | `blueprint-editor-workspace/` | `/workspace` 图编辑工作台、画布、发布队列、Inspector |
| Workshop Dashboard (/tools) | `d3a28729701c48b1ab0318933aa0f8a7` | `workshop-dashboard-tools/` | `/tools` 工具中心、工具分组、嵌入式工具面板 |
| Service Configuration | `2ad41c429f8d4c4c9be9b9a5c2ee9bc3` | `service-configuration/` | 本地服务连接、端点配置、连接诊断状态 |
| Node Inspector Detail | `b9bc27cfd88c4a9baa72fb90420fccb1` | `node-inspector-detail/` | 右侧 Inspector 的节点详情、输入输出、验证信息 |
| Startup & Connection | `d2861440b228452fb1d4334a2a0980e8` | `startup-connection/` | 启动页、等待服务、连接中和连接失败状态 |

每个目录包含：

- `screen.html`：Stitch 生成的 HTML 代码，可用于拆解布局和样式。
- `screenshot.png`：对应屏幕截图，可用于视觉对照。

## 落地原则

- Electron 是前端壳体，Python 仍是业务真源。
- `/tools` 和 `/workspace` 应保留现有路由语义。
- 不把 Stitch 生成的静态假数据直接当作真实业务模型。
- 不重写 gsts 发布、图数据校验、资源加载等 Python 逻辑。
- 不宣称完全替换 PyQt companion；迁移边界需要保留。
- UI 应优先落到现有组件：`ShellLayout`、`NavigationRail`、`TopStatusBar`、`InspectorPane`、`ToolHubPage`、`GraphWorkspacePage`、`GraphWorkspaceCanvas`、`PublishJobCard`。

## 推荐使用顺序

1. 先从 `startup-connection/` 落地启动与连接状态。
2. 再用 `workshop-dashboard-tools/` 改造 `/tools`。
3. 然后用 `blueprint-editor-workspace/` 改造 `/workspace` 主工作台。
4. 最后用 `node-inspector-detail/` 深化 Inspector 选中节点状态。
5. `service-configuration/` 可作为连接设置弹层或独立配置状态的参考。
