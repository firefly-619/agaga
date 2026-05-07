import type { MigrationStatusPayload } from "../lib/api";

type MigrationPageProps = {
  status?: MigrationStatusPayload;
};

function statusLabel(status: string): string {
  return (
    {
      visual_gate_added: "archived baseline",
      active_foundation: "active support",
      api_scaffold_required: "api support pending",
      partial_existing: "partial support",
      planned: "planned",
    }[status] ?? status
  );
}

export function MigrationPage({ status }: MigrationPageProps) {
  const viewModes = status?.view_modes ?? [];
  const stitchScreens = status?.stitch_screens ?? [];
  const apiSurfaces = status?.api_surfaces ?? [];

  return (
    <div className="migration-page" data-testid="migration-page">
      <section className="workspace-hero migration-page__hero">
        <div className="workspace-hero__copy">
          <div className="panel__eyebrow">Migration archive / PyQt companion</div>
          <h2>Legacy parity is supporting context</h2>
          <p>
            Stitch visual gates and PyQt rollout notes stay here as historical evidence. The active workspace now
            centers on genshin-ts TypeScript review, graph overlays, previews, and publish safety.
          </p>
        </div>
        <div className="workspace-hero__selected">
          <span>Archived gate</span>
          <strong>{status?.strategy.visual_gate ?? "waiting for service"}</strong>
        </div>
      </section>

      <section className="workspace-command-strip migration-page__strip">
        <div className="workspace-command-strip__item">
          <span>Archived screens</span>
          <strong>{stitchScreens.length}</strong>
        </div>
        <div className="workspace-command-strip__item">
          <span>PyQt ViewMode</span>
          <strong>{viewModes.length}</strong>
        </div>
        <div className="workspace-command-strip__item">
          <span>API surfaces</span>
          <strong>{apiSurfaces.length}</strong>
        </div>
        <div className="workspace-command-strip__item is-clean">
          <span>PyQt companion</span>
          <strong>preserved</strong>
        </div>
      </section>

      <section className="workspace-panel-grid workspace-panel-grid--editor migration-page__grid">
        <article className="panel">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">Stitch archive</div>
              <h2>visual parity baselines</h2>
              <p>These references are retained for regression context, not as the main product direction.</p>
            </div>
          </div>
          <div className="migration-list">
            {stitchScreens.map((screen) => (
              <div key={screen.id} className="migration-list__row">
                <div>
                  <strong>{screen.id}</strong>
                  <span>{screen.route}</span>
                </div>
                <em>{statusLabel(screen.status)}</em>
              </div>
            ))}
          </div>
        </article>

        <article className="panel">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">PyQt companion</div>
              <h2>supporting view modes</h2>
              <p>PyQt stays available as a companion path while /workspace becomes the graph review surface.</p>
            </div>
          </div>
          <div className="migration-list">
            {viewModes.map((mode) => (
              <div key={mode.id} className="migration-list__row">
                <div>
                  <strong>{mode.label || mode.id}</strong>
                  <span>{mode.id}</span>
                </div>
                <em>{statusLabel(mode.status)}</em>
              </div>
            ))}
          </div>
        </article>

        <article className="panel">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">API Surfaces</div>
              <h2>runtime service boundaries</h2>
              <p>Renderer code continues to consume FastAPI instead of reaching around Python runtime ownership.</p>
            </div>
          </div>
          <div className="migration-list">
            {apiSurfaces.map((surface) => (
              <div key={surface.id} className="migration-list__row">
                <div>
                  <strong>{surface.id}</strong>
                  <span>{surface.prefix}</span>
                </div>
                <em>{statusLabel(surface.status)}</em>
              </div>
            ))}
          </div>
        </article>
      </section>
    </div>
  );
}
