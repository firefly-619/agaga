import { useEffect, useState } from "react";

import type { ServiceEvent, SessionPayload } from "../lib/api";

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

function formatEventPayload(payload: Record<string, unknown>): string {
  const entries = Object.entries(payload);
  if (entries.length === 0) {
    return "无载荷";
  }
  return entries
    .slice(0, 3)
    .map(([key, value]) => `${key}=${String(value)}`)
    .join(" / ");
}

export function ServiceConfigurationPage(props: {
  serviceUrl: string;
  connectionState: ConnectionState;
  statusText: string;
  session?: SessionPayload;
  recentEvents: ServiceEvent[];
  onServiceUrlChange: (serviceUrl: string) => void;
}) {
  const { serviceUrl, connectionState, statusText, session, recentEvents, onServiceUrlChange } = props;
  const [draftServiceUrl, setDraftServiceUrl] = useState(serviceUrl);

  useEffect(() => {
    setDraftServiceUrl(serviceUrl);
  }, [serviceUrl]);

  return (
    <div className="service-page" data-testid="service-configuration-page">
      <section className="panel service-page__primary">
        <div className="service-page__header">
          <div>
            <div className="panel__eyebrow">服务</div>
            <h2>服务配置</h2>
            <p>初始化 Electron 壳体握手，同时不把 Python 持有的行为搬进 renderer。</p>
          </div>
          <span className={`chip chip--job chip--${connectionState === "online" ? "completed" : "validating"}`}>
            {connectionLabel(connectionState)}
          </span>
        </div>

        <form
          className="service-page__endpoint-form"
          onSubmit={(event) => {
            event.preventDefault();
            onServiceUrlChange(draftServiceUrl);
          }}
        >
          <label className="form-field">
            <span>服务端点 URL</span>
            <input
              className="service-config__input"
              value={draftServiceUrl}
              onChange={(event) => setDraftServiceUrl(event.target.value)}
            />
          </label>
          <button type="submit" className="btn btn--secondary" disabled={!draftServiceUrl.trim()}>
            应用端点
          </button>
        </form>

        <div className="service-page__grid">
          <article className="service-page__tile service-page__tile--online">
            <span>当前包</span>
            <strong>{session?.current_package_name ?? "正在加载包"}</strong>
          </article>
          <article className="service-page__tile">
            <span>工作区根目录</span>
            <strong>{session?.workspace_root ?? "等待会话载荷"}</strong>
          </article>
          <article className="service-page__tile">
            <span>模式</span>
            <strong>{session?.current_mode ?? "未知"}</strong>
          </article>
        </div>

        <div className="service-page__boundary">
          <div className="panel__eyebrow">运行边界</div>
          <p>
            Python 持有会话、资源、校验、图文档和编译注入。Electron 负责导航、渲染、
            焦点状态和操作控制。
          </p>
        </div>
      </section>

      <section className="panel service-page__secondary">
        <div className="service-page__header">
          <div>
            <div className="panel__eyebrow">连接日志</div>
            <h2>最近服务事件</h2>
            <p>{statusText}</p>
          </div>
        </div>

        <div className="service-log">
          {recentEvents.slice(0, 10).map((event) => (
            <article key={event.event_id} className="service-log__row">
              <span>{event.topic}</span>
              <strong>{formatEventPayload(event.payload)}</strong>
            </article>
          ))}
          {recentEvents.length === 0 ? (
            <div className="empty-state empty-state--accent">
              暂无服务事件。检查启动和图焦点时可以保持此面板打开。
            </div>
          ) : null}
        </div>
      </section>
    </div>
  );
}
