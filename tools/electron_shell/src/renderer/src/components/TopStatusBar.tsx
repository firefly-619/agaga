type ConnectionState = "connecting" | "online" | "degraded";

function connectionLabel(state: ConnectionState): string {
  if (state === "online") {
    return "服务在线";
  }
  if (state === "degraded") {
    return "轮询兜底";
  }
  return "连接中";
}

function connectionAccent(state: ConnectionState): string {
  if (state === "online") {
    return "online";
  }
  if (state === "degraded") {
    return "degraded";
  }
  return "connecting";
}

export function TopStatusBar(props: {
  routeTitle: string;
  routeDescription: string;
  currentPackageName: string;
  currentModeLabel: string;
  connectionState: ConnectionState;
  statusText: string;
  selectedGraphId: string;
  onOpenGraph: () => void;
  openGraphDisabled: boolean;
}) {
  const {
    routeTitle,
    routeDescription,
    currentPackageName,
    currentModeLabel,
    connectionState,
    statusText,
    selectedGraphId,
    onOpenGraph,
    openGraphDisabled,
  } = props;

  return (
    <header className="topbar" data-testid="top-status-bar">
      <div className="topbar__hero">
        <div className="topbar__kicker">Miliastra 奇境工坊</div>
        <div className="topbar__title-row">
          <h1>{routeTitle}</h1>
          <span className="topbar__route-chip">
            {selectedGraphId ? "焦点已锁定" : "等待焦点"}
          </span>
        </div>
        <p>{routeDescription}</p>
      </div>
      <div className="topbar__aside">
        <div className="topbar__status-grid">
          <article className="status-card status-card--project">
            <div className="status-card__label">包</div>
            <div className="status-card__value">{currentPackageName}</div>
          </article>
          <article className="status-card status-card--mode">
            <div className="status-card__label">模式</div>
            <div className="status-card__value">{currentModeLabel}</div>
          </article>
          <article className={`status-card status-card--${connectionAccent(connectionState)}`}>
            <div className="status-card__label">连接</div>
            <div className="status-card__value">{connectionLabel(connectionState)}</div>
          </article>
        </div>
        <button
          type="button"
          className="btn btn--primary topbar__action"
          onClick={onOpenGraph}
          disabled={openGraphDisabled}
        >
          {selectedGraphId ? `在工作区打开 ${selectedGraphId}` : "打开当前蓝图"}
        </button>
        <div className="topbar__status-note">{statusText}</div>
      </div>
    </header>
  );
}
