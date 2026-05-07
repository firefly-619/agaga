import { toolGroupLabel, toolSurfaceHint, toolSurfaceLabel } from "../appCopy";
import type {
  GraphFocusRequest,
  GraphInspectorPayload,
  GraphValidationIssue,
  ToolItem,
  ValidationPayload,
} from "../lib/api";
import { toolTone } from "../lib/toolPresentation";
import type {
  GraphEditorSessionBridge,
  GraphEditorSessionSnapshot,
} from "./graph/graphEditorSession";

function buildFocusRequest(graphId: string, issue: GraphValidationIssue): GraphFocusRequest {
  return {
    graph_id: graphId,
    node_id: issue.node_id,
    edge_id: issue.edge_id,
    source_node_id: issue.source_node_id,
    target_node_id: issue.target_node_id,
    origin: "validation_issue",
  };
}

function formatPortList(ports: string[]): string {
  return ports.length ? ports.join(", ") : "无";
}

function nodeTypeLabel(nodeDefRef?: { kind: string; key: string } | null): string {
  if (!nodeDefRef) {
    return "本地节点";
  }
  return `${nodeDefRef.kind} / ${nodeDefRef.key}`;
}

export function InspectorPane(props: {
  selectedTool: ToolItem | null;
  graphInspector?: GraphInspectorPayload;
  graphValidation?: ValidationPayload;
  editorSession?: GraphEditorSessionSnapshot | null;
  editorBridge?: GraphEditorSessionBridge | null;
  serviceContext?: {
    serviceUrl: string;
    connectionState: "connecting" | "online" | "degraded";
    statusText: string;
  } | null;
  onFocusGraphRequest?: (request: GraphFocusRequest) => void;
}) {
  const {
    selectedTool,
    graphInspector,
    graphValidation,
    editorSession,
    editorBridge,
    serviceContext,
    onFocusGraphRequest,
  } = props;

  if (serviceContext) {
    return (
      <aside className="inspector-pane" data-testid="inspector-pane">
        <div className="inspector-pane__hero inspector-pane__hero--runtime">
          <div className="panel__eyebrow">服务检查器</div>
          <h2>本地运行时</h2>
          <p className="inspector-pane__summary">{serviceContext.statusText}</p>
          <div className="inspector-pane__hero-badges">
            <span className="chip chip--tool chip--hero">{serviceContext.connectionState}</span>
            <span className="chip chip--tool chip--hero">Python 真源</span>
          </div>
        </div>

        <section className="inspector-pane__section">
          <div className="inspector-pane__section-title">端点</div>
          <div className="command-preview">{serviceContext.serviceUrl}</div>
        </section>

        <section className="inspector-pane__section">
          <div className="inspector-pane__section-title">边界</div>
          <div className="empty-inline">
            renderer 可以改变焦点和展示状态，但图文档、校验、资源和编译注入仍由服务持有。
          </div>
        </section>
      </aside>
    );
  }

  if (selectedTool) {
    const tone = toolTone(selectedTool);

    return (
      <aside className="inspector-pane" data-testid="inspector-pane">
        <div className={`inspector-pane__hero inspector-pane__hero--${tone}`}>
          <div className="panel__eyebrow">工具简报</div>
          <h2>{selectedTool.title}</h2>
          <p className="inspector-pane__summary">
            {selectedTool.description || "此链路暂无工具说明。"}
          </p>
          <div className="inspector-pane__hero-badges">
            <span className="chip chip--tool chip--hero">{toolGroupLabel(selectedTool.group || "preview")}</span>
            <span className="chip chip--tool chip--hero">{toolSurfaceLabel(selectedTool.surface || "embedded")}</span>
          </div>
        </div>

        <section className="inspector-pane__section">
          <div className="inspector-pane__section-title">入口画像</div>
          <div className="metric-grid">
            <div className="metric-card">
              <span>分组</span>
              <strong>{toolGroupLabel(selectedTool.group || "preview")}</strong>
            </div>
            <div className="metric-card">
              <span>载体</span>
              <strong>{toolSurfaceLabel(selectedTool.surface || "embedded")}</strong>
            </div>
          </div>
        </section>

        <section className="inspector-pane__section">
          <div className="inspector-pane__section-title">启动说明</div>
          <div className="empty-inline">
            {selectedTool.availability_reason || toolSurfaceHint(selectedTool.surface || "embedded")}
          </div>
        </section>

        {selectedTool.command?.length ? (
          <section className="inspector-pane__section">
            <div className="inspector-pane__section-title">命令预览</div>
            <div className="command-preview">{selectedTool.command.join(" ")}</div>
          </section>
        ) : null}
      </aside>
    );
  }

  const graphTone = graphInspector?.graph_type === "client" ? "graph-client" : "graph-server";
  const validationIssues = editorSession?.validationIssues ?? graphValidation?.issue_details ?? [];
  const focusedNode = editorSession?.focusedNode ?? null;
  const focusedEdge = editorSession?.focusedEdge ?? null;

  return (
    <aside className="inspector-pane" data-testid="inspector-pane">
      <div className={`inspector-pane__hero inspector-pane__hero--${graphTone}`}>
        <div className="panel__eyebrow">蓝图检查器</div>
        <h2>{graphInspector?.name || editorSession?.graphName || "等待蓝图焦点"}</h2>
        <p className="inspector-pane__summary">
          {focusedNode
            ? `正在编辑节点 ${focusedNode.title}，使用实时草稿状态和共享画布选择。`
            : focusedEdge
              ? `正在从共享编辑会话检查边 ${focusedEdge.id} 及其源/目标端点。`
              : graphInspector
                ? `${graphInspector.graph_type} / ${
                    graphInspector.is_shared ? "共享蓝图" : "包内蓝图"
                  } / ${graphInspector.reference_count} 个引用`
                : "选择蓝图以检查指标、校验输出和当前运行状态。"}
        </p>
      </div>

      {graphInspector ? (
        <>
          <section className="inspector-pane__section">
            <div className="inspector-pane__section-title">核心指标</div>
            <div className="metric-grid">
              <div className="metric-card">
                <span>节点</span>
                <strong>{graphInspector.node_count}</strong>
              </div>
              <div className="metric-card">
                <span>边</span>
                <strong>{graphInspector.edge_count}</strong>
              </div>
              <div className="metric-card">
                <span>变量</span>
                <strong>{graphInspector.variable_count}</strong>
              </div>
              <div className="metric-card">
                <span>问题</span>
                <strong>{graphValidation?.issue_count ?? 0}</strong>
              </div>
            </div>
          </section>

          {focusedNode ? (
            <section className="inspector-pane__section">
              <div className="inspector-pane__section-title">节点属性</div>
              <div className="node-detail" data-testid="node-inspector-detail">
                <div className="node-detail__identity">
                  <span>所选节点</span>
                  <strong>{focusedNode.id}</strong>
                </div>
                <div className="node-detail__meta-grid">
                  <div>
                    <span>分类</span>
                    <strong>{focusedNode.category || "未分类"}</strong>
                  </div>
                  <div>
                    <span>类型</span>
                    <strong>{nodeTypeLabel(focusedNode.node_def_ref)}</strong>
                  </div>
                  <div>
                    <span>输入</span>
                    <strong>{focusedNode.inputs.length}</strong>
                  </div>
                  <div>
                    <span>输出</span>
                    <strong>{focusedNode.outputs.length}</strong>
                  </div>
                </div>
              </div>
              <label className="form-field">
                <span>标题</span>
                <input
                  className="search-input"
                  value={focusedNode.title}
                  onChange={(event) => editorBridge?.updateNodeField("title", event.target.value)}
                />
              </label>
              <label className="form-field">
                <span>注释块</span>
                <textarea
                  className="inspector-textarea"
                  value={focusedNode.custom_comment ?? ""}
                  onChange={(event) => editorBridge?.updateNodeField("custom_comment", event.target.value)}
                />
              </label>
              <label className="form-field">
                <span>行内注释</span>
                <input
                  className="search-input"
                  value={focusedNode.inline_comment ?? ""}
                  onChange={(event) => editorBridge?.updateNodeField("inline_comment", event.target.value)}
                />
              </label>
              <div className="inspector-pane__subsection-title">端口</div>
              <div className="port-list">
                <div className="port-list__column">
                  <span>输入</span>
                  <strong>{formatPortList(focusedNode.inputs)}</strong>
                </div>
                <div className="port-list__column">
                  <span>输出</span>
                  <strong>{formatPortList(focusedNode.outputs)}</strong>
                </div>
              </div>
              <div className="inspector-pane__subsection-title">输入常量</div>
              {focusedNode.inputs.map((portName) => (
                <label key={portName} className="form-field">
                  <span>{portName}</span>
                  <input
                    className="search-input"
                    value={String(focusedNode.input_constants?.[portName] ?? "")}
                    onChange={(event) =>
                      editorBridge?.updateNodeInputConstant(portName, event.target.value)
                    }
                  />
                </label>
              ))}
              {focusedNode.inputs.length === 0 ? (
                <div className="empty-inline">此节点没有暴露可编辑的输入常量。</div>
              ) : null}
            </section>
          ) : null}

          {focusedEdge ? (
            <section className="inspector-pane__section">
              <div className="inspector-pane__section-title">边焦点</div>
              <div className="edge-detail" data-testid="edge-inspector-detail">
                <div>
                  <span>源端口</span>
                  <strong>{focusedEdge.src_port}</strong>
                </div>
                <div>
                  <span>目标端口</span>
                  <strong>{focusedEdge.dst_port}</strong>
                </div>
              </div>
              <div className="metric-grid">
                <div className="metric-card">
                  <span>边</span>
                  <strong>{focusedEdge.id}</strong>
                </div>
                <div className="metric-card">
                  <span>源</span>
                  <strong>{focusedEdge.src_node}</strong>
                </div>
                <div className="metric-card">
                  <span>目标</span>
                  <strong>{focusedEdge.dst_node}</strong>
                </div>
              </div>
            </section>
          ) : null}

          {editorSession?.saveState === "conflict" || editorSession?.saveState === "save_error" ? (
            <section className="inspector-pane__section">
              <div className="inspector-pane__section-title">草稿恢复</div>
              <div className="empty-inline">{editorSession.errorMessage || "可进行草稿恢复。"}</div>
              <div className="inspector-pane__action-row">
                <button type="button" className="btn btn--ghost" onClick={() => void editorBridge?.reloadServerCopy()}>
                  重新加载服务端副本
                </button>
                <button type="button" className="btn btn--ghost" onClick={() => editorBridge?.discardLocalDraft()}>
                  丢弃本地草稿
                </button>
                <button type="button" className="btn btn--secondary" onClick={() => void editorBridge?.retrySaveAfterReload()}>
                  重新加载后重试保存
                </button>
              </div>
            </section>
          ) : null}

          {validationIssues.length ? (
            <section className="inspector-pane__section">
              <div className="inspector-pane__section-title">校验备注</div>
              <div className="issue-list">
                {validationIssues.slice(0, 8).map((issue, index) => (
                  <button
                    key={`${issue.message}-${index}`}
                    type="button"
                    className="issue-list__item issue-list__item--button"
                    onClick={() =>
                      onFocusGraphRequest?.(buildFocusRequest(graphInspector.graph_id, issue))
                    }
                  >
                    <span>
                      <em>{issue.node_id || issue.edge_id || issue.owner_id || "图"}</em>
                      {issue.message}
                    </span>
                    <strong>{issue.severity}</strong>
                  </button>
                ))}
              </div>
            </section>
          ) : (
            <section className="inspector-pane__section">
              <div className="inspector-pane__section-title">当前状态</div>
              <div className="empty-inline">
                当前没有阻塞此蓝图的校验问题。可以继续编译并注入。
              </div>
            </section>
          )}
        </>
      ) : null}
    </aside>
  );
}
