import { toolGroupLabel, toolSurfaceHint, toolSurfaceLabel } from "../appCopy";
import type { ToolItem } from "../lib/api";
import { toolActionLabel, toolStatusText, toolTone } from "../lib/toolPresentation";

export function ToolCard(props: {
  tool: ToolItem;
  active: boolean;
  onSelect: () => void;
  onAction: () => void;
}) {
  const { tool, active, onSelect, onAction } = props;
  const tone = toolTone(tool);
  const actionLabel = toolActionLabel(tool);

  return (
    <article
      data-testid={`tool-card-${tool.tool_id}`}
      className={`tool-surface-card tool-surface-card--${tone} ${active ? "is-active" : ""} ${
        !tool.available ? "is-unavailable" : ""
      }`}
    >
      <button type="button" className="tool-surface-card__body" onClick={onSelect}>
        <div className="tool-surface-card__header">
          <div>
            <div className="tool-surface-card__eyebrow">
              {toolGroupLabel(tool.group || "preview")} / {toolSurfaceLabel(tool.surface || "embedded")}
            </div>
            <div className="tool-surface-card__title-row">
              <div className="tool-surface-card__title">{tool.title}</div>
              <div className="tool-surface-card__action-hint">{actionLabel}</div>
            </div>
            <div className="tool-surface-card__meta">
              <span>{toolSurfaceHint(tool.surface || "embedded")}</span>
              <span>{toolStatusText(tool)}</span>
            </div>
          </div>
          <span className={`chip chip--tool chip--${tool.surface || tool.kind}`}>
            {toolStatusText(tool)}
          </span>
        </div>
        <div className="tool-surface-card__description">{tool.description || "暂无说明。"}</div>
        {tool.availability_reason ? (
          <div className="tool-surface-card__reason">{tool.availability_reason}</div>
        ) : null}
      </button>
      <button
        type="button"
        className={`btn ${tool.available ? "btn--secondary" : "btn--ghost"}`}
        onClick={onAction}
      >
        {actionLabel}
      </button>
    </article>
  );
}
