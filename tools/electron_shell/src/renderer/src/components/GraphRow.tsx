import type { GraphItem } from "../lib/api";

export function GraphRow(props: {
  graph: GraphItem;
  active: boolean;
  onSelect: () => void;
  onOpen: () => void;
  onPublish: () => void;
  busy: boolean;
}) {
  const { graph, active, onSelect, onOpen, onPublish, busy } = props;
  const scopeLabel = graph.is_shared ? "共享蓝图" : "包内蓝图";
  const secondaryText = graph.folder_path ? `路径 / ${graph.folder_path}` : "路径 / 未记录";

  return (
    <article
      data-testid={`graph-row-${graph.graph_id}`}
      className={`graph-row graph-row--${graph.graph_type} ${active ? "is-active" : ""}`}
      onClick={onSelect}
      onKeyDown={(event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          onSelect();
        }
      }}
      role="button"
      tabIndex={0}
    >
      <div className="graph-row__header">
        <div>
          <div className="graph-row__eyebrow">{scopeLabel}</div>
          <div className="graph-row__title">{graph.name}</div>
          <div className="graph-row__subtitle">{graph.graph_id}</div>
          <div className="graph-row__meta-strip">
            <span>{graph.graph_type}</span>
            <span>{secondaryText}</span>
          </div>
        </div>
        <div className="graph-row__badge-cluster">
          <span className={`chip chip--graph-type chip--${graph.graph_type}`}>{graph.graph_type}</span>
          <span className="chip chip--scope">{scopeLabel}</span>
        </div>
      </div>
      <div className="graph-row__desc">
        {graph.description || "暂无摘要。打开编辑器以检查节点流和校验输出。"}
      </div>
      <div className="graph-row__actions">
        <button
          type="button"
          className="btn btn--secondary"
          onClick={(event) => {
            event.stopPropagation();
            onOpen();
          }}
          disabled={busy}
        >
          打开画布
        </button>
        <button
          type="button"
          className="btn btn--primary"
          onClick={(event) => {
            event.stopPropagation();
            onPublish();
          }}
          disabled={busy}
        >
          编译并注入
        </button>
      </div>
    </article>
  );
}
