import { toolGroupPitch, toolSurfaceLabel } from "../appCopy";
import type { ToolItem } from "../lib/api";
import { groupTools, toolActionLabel, toolStatusText, toolTone } from "../lib/toolPresentation";

function toolIcon(tool: ToolItem): string {
  if (tool.surface === "embedded") {
    return tool.group === "authoring" ? "design_services" : "web_asset";
  }
  if (tool.surface === "external") {
    return "animation";
  }
  if (tool.surface === "native") {
    return "devices";
  }
  return "dashboard_customize";
}

export function ToolHubPage(props: {
  tools: ToolItem[];
  activeToolId: string;
  onSelectTool: (toolId: string) => void;
  onActionTool: (tool: ToolItem) => void;
}) {
  const { tools, activeToolId, onSelectTool, onActionTool } = props;
  const groups = groupTools(tools);
  const activeTool = tools.find((item) => item.tool_id === activeToolId) ?? null;
  const activeEmbeddedTool =
    activeTool && activeTool.surface === "embedded" && activeTool.available ? activeTool : null;
  const routeSource =
    activeTool?.url ||
    activeTool?.command?.join(" ") ||
    activeTool?.availability_reason ||
    "No route selected";

  return (
    <div className="tool-hub" data-testid="tool-hub-page">
      <section className="tool-hub__main tool-hub__console">
        <div className="tool-hub__hero">
          <div>
            <h2>Workshop Dashboard</h2>
            <p>Command Deck / UI Authoring Suite</p>
          </div>
        </div>
        <div className="tool-hub__overview-strip tool-hub__sr-summary" data-testid="tool-hub-overview-strip">
          <span>Planned / Notes</span>
        </div>

        <div className="tool-group-list">
          {groups.map((group) => (
            <section key={group.id} className="tool-group">
              <div className="tool-group__title-row">
                <div>
                  <span className="tool-group__icon material-symbols-outlined" aria-hidden="true">
                    {group.id === "runtime" ? "play_circle" : group.id === "authoring" ? "edit_square" : "visibility"}
                  </span>
                  <div className="tool-group__title">{group.label}</div>
                </div>
              </div>
              <div className="tool-group__grid">
                {group.tools.map((tool) => (
                  <article
                    key={tool.tool_id}
                    data-testid={`tool-card-${tool.tool_id}`}
                    className={`tool-surface-card tool-surface-card--${toolTone(tool)} ${
                      tool.tool_id === activeToolId ? "is-active" : ""
                    } ${!tool.available ? "is-unavailable" : ""}`}
                  >
                    <button type="button" className="tool-surface-card__body" onClick={() => onSelectTool(tool.tool_id)}>
                      <div className="tool-surface-card__header">
                        <div className="tool-surface-card__icon material-symbols-outlined" aria-hidden="true">
                          {toolIcon(tool)}
                        </div>
                        <div className="tool-surface-card__copy">
                          <div className="tool-surface-card__title-row">
                            <div className="tool-surface-card__title">{tool.title}</div>
                            {!tool.available ? (
                              <span className="tool-surface-card__version">Planned</span>
                            ) : tool.tool_id === activeToolId ? (
                              <span className="tool-surface-card__version">v2.4.1</span>
                            ) : null}
                          </div>
                          <div className="tool-surface-card__description">
                            {tool.description || toolGroupPitch(tool.group || "preview")}
                          </div>
                          <div className="tool-surface-card__meta">
                            <span>{toolStatusText(tool)}</span>
                          </div>
                        </div>
                      </div>
                    </button>
                    <button type="button" className="tool-surface-card__action" onClick={() => onActionTool(tool)}>
                      {toolActionLabel(tool)}
                    </button>
                  </article>
                ))}
              </div>
            </section>
          ))}
        </div>

        <section className="tool-hub__deck" data-testid="tool-hub-deck" aria-label="Live Deck">
          <div className="tool-hub__deck-shell">
            {activeEmbeddedTool?.url ? (
              <iframe
                className="tool-frame"
                data-testid="tool-hub-frame"
                src={activeEmbeddedTool.url}
                title={activeEmbeddedTool.title}
                sandbox="allow-same-origin allow-scripts allow-forms allow-popups allow-downloads"
              />
            ) : (
              <div className="tool-deck-empty empty-state empty-state--accent">
                <div className="panel__eyebrow">{activeTool ? "Route Notes" : "Waiting"}</div>
                <strong>
                  {activeTool
                    ? activeTool.available
                      ? "This route launches outside the embedded deck."
                      : "This migration route is tracked; it is not a broken tool."
                    : "Select a tool card to load the live deck."}
                </strong>
                <p>{activeTool?.availability_reason || "The route stays available through its existing launch boundary."}</p>
              </div>
            )}
          </div>

          <div className="tool-hub__detail-grid">
            <div className="tool-hub__detail">
              <span>Route Status</span>
              <strong>{activeTool ? toolStatusText(activeTool) : "No route selected"}</strong>
            </div>
            <div className="tool-hub__detail">
              <span>Action</span>
              <strong>{activeTool ? toolActionLabel(activeTool) : "Select route"}</strong>
            </div>
            <div className="tool-hub__detail">
              <span>Route Source</span>
              <strong>{routeSource}</strong>
            </div>
          </div>
          <div className="tool-hub__command-log" data-testid="tool-hub-command-log">
            <div>[deck] active={activeTool?.tool_id || "none"}</div>
            <div>[surface] {activeTool ? toolSurfaceLabel(activeTool.surface || activeTool.kind) : "waiting"}</div>
            <div>[status] {activeTool ? toolStatusText(activeTool) : "idle"}</div>
          </div>
        </section>
      </section>
    </div>
  );
}
