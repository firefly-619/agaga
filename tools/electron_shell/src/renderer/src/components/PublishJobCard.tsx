import type { PublishJob } from "../lib/api";

function formatTimestamp(value: string | undefined): string {
  if (!value) {
    return "-";
  }
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return value;
  }
  return date.toLocaleString("en-GB", { hour12: false });
}

function statusLabel(status: string): string {
  return (
    {
      queued: "排队中",
      validating: "校验中",
      compiled_ir: "IR 已导出",
      running: "运行中",
      completed: "已完成",
      failed: "失败",
    }[status] ?? status
  );
}

function timelineIndex(status: string): number {
  return (
    {
      queued: 0,
      validating: 1,
      compiled_ir: 2,
      running: 3,
      completed: 4,
      failed: 3,
    }[status] ?? 0
  );
}

export function PublishJobCard(props: {
  job: PublishJob;
  onReveal: (targetPath: string) => void;
}) {
  const { job, onReveal } = props;
  const currentStep = timelineIndex(job.status);
  const steps = ["排队", "校验", "导出 IR", "运行", "完成"];

  return (
    <article className={`job-card job-card--${job.status}`}>
      <div className="job-card__header">
        <div>
          <div className="job-card__title">{job.graph_id}</div>
          <div className="job-card__meta">
            <span>{job.mode}</span>
            <span>{formatTimestamp(job.updated_at)}</span>
          </div>
        </div>
        <span className={`chip chip--job chip--${job.status}`}>{statusLabel(job.status)}</span>
      </div>

      <div className="job-card__timeline">
        {steps.map((step, index) => (
          <div
            key={step}
            className={`job-card__step ${index <= currentStep ? "is-done" : ""} ${
              index === currentStep ? "is-current" : ""
            } ${job.status === "failed" && index === currentStep ? "is-failed" : ""}`}
          >
            {step}
          </div>
        ))}
      </div>

      {job.error ? <div className="job-card__error">{job.error}</div> : null}

      {job.diagnostics.length > 0 ? (
        <div className="job-card__diagnostics">
          <div className="job-card__section-title">最新诊断</div>
          {job.diagnostics.slice(-3).map((item) => (
            <div key={item}>{item}</div>
          ))}
        </div>
      ) : null}

      <div className="job-card__actions">
        {job.report_path ? (
          <button type="button" className="btn btn--secondary" onClick={() => onReveal(job.report_path ?? "")}>
            打开报告
          </button>
        ) : null}
        {job.gia_path ? (
          <button type="button" className="btn btn--ghost" onClick={() => onReveal(job.gia_path ?? "")}>
            打开 GIA
          </button>
        ) : null}
        {job.gil_out_path ? (
          <button type="button" className="btn btn--ghost" onClick={() => onReveal(job.gil_out_path ?? "")}>
            打开 GIL
          </button>
        ) : null}
      </div>
    </article>
  );
}
