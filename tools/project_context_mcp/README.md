# Ayaya 项目上下文 MCP

这个 MCP 是给 AI 助手、IDE 或其他支持 MCP 的客户端用的“项目了解助手”。

它的作用不是运行 Ayaya，也不是修改代码，而是把 `D:\xiaowang` 工作区整理成一组安全、只读、可查询的工具。接入之后，AI 可以先通过 MCP 了解项目结构、架构边界、关键文件、符号和搜索结果，再决定该读哪些代码、改哪里、跑什么验证。

## 它有什么用

在这个仓库里，主项目、Electron 壳、PyQt companion、gsts bridge、`bgm_synthesizer` 嵌套仓库放在同一个工作区里。直接让 AI 盲目翻文件，很容易读到缓存、产物、备份目录，或者混淆架构边界。

这个 MCP 主要解决这些问题：

- 快速回答“这个项目有哪些部分，各自负责什么”。
- 帮 AI 找到该读的文件，而不是在 `.venv`、`node_modules`、备份和输出目录里浪费时间。
- 让 AI 用受限读取和搜索了解项目，降低误读无关文件的概率。
- 明确 Ayaya 的边界：Python 是业务真源，Electron 是壳，PyQt companion 仍有图编辑器相关行为。
- 让排查问题时可以先看目录、符号、搜索结果和 git 状态，再动手改代码。

适合在这些场景使用：

- 开始一个新任务前，让 AI 先了解项目全貌。
- 不确定某个功能在哪个目录时，让 AI 搜索或列文件。
- 想让 AI 解释某个模块前，先让它读取有限行数和符号概览。
- 改代码前，让 AI 查看当前 git 状态，避免混到别人的未提交改动。
- 在 MCP 客户端里长期接入，让每次会话都能快速获得本地项目上下文。

## 安全边界

这个 MCP 是只读的。它不会写文件、删除文件、安装依赖、启动服务或提交代码。

所有基于路径的工具都会限制在配置的工作区根目录内。默认工作区根目录是 `Ayaya_Miliastra_Editor-main` 的父目录，也就是当前机器上的：

```text
D:\xiaowang
```

默认会过滤这些噪音目录：

- `.git`
- `.venv`
- `node_modules`
- `__pycache__`
- `.pytest_cache`
- `dist`
- `dist-electron`
- `outputs`
- `_tmp_gsts`
- `_tmp_gsts_pkg`
- `Ayaya_backup_20260311`

## 提供的工具

### `project_overview`

用途：获取工作区概览。

它会返回工作区根目录、主项目目录、架构边界、常见清单文件和根目录条目。AI 一般应该先调用这个工具，用它确认当前项目的基本地图。

适合回答：

- 这个工作区里有哪些项目？
- Ayaya 的 Python、Electron、PyQt、gsts bridge 分别在哪里？
- 有哪些 README、依赖文件、package.json 可以继续读？

### `directory_tree`

用途：查看某个目录的浅层目录树。

它适合在不知道目录结构时使用，比如先看 `Ayaya_Miliastra_Editor-main/app`、`tools` 或 `engine` 下有什么。它会过滤缓存、依赖和产物目录，避免输出太吵。

### `list_files`

用途：列出文件。

可以配合 `glob` 只找某类文件，比如：

- `**/*.py`
- `**/*.ts`
- `**/*.tsx`
- `**/package.json`

适合在改代码前定位候选文件。

### `read_file`

用途：读取工作区内文本文件的指定行范围。

它支持 `start_line`、`max_lines`、`max_chars`，避免一次把大文件全塞进上下文。AI 用它读代码时，可以一段一段看，比较稳。

### `search_text`

用途：搜索文本。

有 `rg` 时会优先使用 `ripgrep`，没有时使用 Python fallback。可以限制目录、glob、结果数量，也可以选择固定字符串搜索。

适合查：

- 某个函数名在哪里被调用。
- 某个路由、命令、配置项在哪里定义。
- README 或代码里是否提到某条架构约束。

### `symbol_overview`

用途：查看源码文件里的顶层符号。

Python 文件会通过 `ast` 解析类和函数；TypeScript/JavaScript 文件会用轻量规则提取常见声明。它适合在完整读取文件前先看“这个文件大概有哪些类和函数”。

### `git_status`

用途：查看当前 git 工作区状态。

它会返回受限数量的 `git status --short` 结果。改代码前可以先看一眼，避免把已有改动误认为自己刚产生的改动。

## MCP 客户端配置

在支持 MCP 的客户端里添加一个 server，示例：

```json
{
  "mcpServers": {
    "ayaya-project-context": {
      "command": "python",
      "args": ["-m", "tools.project_context_mcp.server"],
      "cwd": "D:\\xiaowang\\Ayaya_Miliastra_Editor-main",
      "env": {
        "AYAYA_PROJECT_CONTEXT_ROOT": "D:\\xiaowang"
      }
    }
  }
}
```

字段说明：

- `command`: 使用本机 Python 启动 MCP。
- `args`: 以模块方式启动 `tools.project_context_mcp.server`。
- `cwd`: 必须指向主项目目录，这样 Python 能导入 `tools.project_context_mcp`。
- `AYAYA_PROJECT_CONTEXT_ROOT`: 限定 MCP 可查看的工作区根目录。

## 手动冒烟测试

在 PowerShell 里进入主项目目录：

```powershell
cd D:\xiaowang\Ayaya_Miliastra_Editor-main
```

然后执行：

```powershell
@'
{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"manual","version":"0"}}}
{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"project_overview","arguments":{}}}
'@ |
  python -m tools.project_context_mcp.server
```

如果输出里能看到：

- `serverInfo.name` 是 `ayaya-project-context`
- `tools/list` 返回工具列表
- `project_overview` 返回 `workspace_root`、`architecture`、`manifests`

就说明 MCP 可以正常启动并响应请求。

## 推荐使用顺序

新会话或新任务开始时，建议这样用：

1. 调 `project_overview`，先确认项目地图。
2. 调 `directory_tree` 或 `list_files`，找到相关目录和文件。
3. 调 `search_text`，定位关键词、调用点或配置项。
4. 调 `symbol_overview`，先看目标文件有哪些类和函数。
5. 调 `read_file`，只读取需要的行范围。
6. 改代码前调 `git_status`，确认当前工作区是否已有未提交改动。

这样 AI 会更像“先看地图再动手”，不容易在大仓库里迷路。
