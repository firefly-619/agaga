import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import type { MigrationStatusPayload } from "../lib/api";
import { MigrationPage } from "./MigrationPage";

const STATUS: MigrationStatusPayload = {
  ok: true,
  strategy: {
    visual_gate: "archived_stitch_visual_baseline",
    pyqt_rollout: "companion_preserved",
    source_of_truth: "genshin_ts_review_workspace",
  },
  stitch_screens: [
    {
      id: "workshop-dashboard-tools",
      route: "/tools",
      reference: "stitch_exports/design_system_implementation/workshop-dashboard-tools/screenshot.png",
      status: "visual_gate_added",
    },
  ],
  api_surfaces: [
    { id: "resources", prefix: "/api/v1/resources", status: "partial_existing" },
    { id: "todos", prefix: "/api/v1/todos", status: "planned" },
  ],
  view_modes: [
    { id: "template", index: 0, label: "Template", status: "api_scaffold_required", pyqt_parallel: true },
    { id: "graph_editor", index: 8, label: "Graph editor", status: "active_foundation", pyqt_parallel: true },
  ],
};

describe("MigrationPage", () => {
  it("renders migration history as supporting context", () => {
    render(<MigrationPage status={STATUS} />);

    expect(screen.getByTestId("migration-page")).toBeInTheDocument();
    expect(screen.getByText("Legacy parity is supporting context")).toBeInTheDocument();
    expect(screen.getByText("visual parity baselines")).toBeInTheDocument();
    expect(screen.getByText("workshop-dashboard-tools")).toBeInTheDocument();
    expect(screen.getByText("/api/v1/todos")).toBeInTheDocument();
    expect(screen.getByText("Graph editor")).toBeInTheDocument();
    expect(screen.getByText("active support")).toBeInTheDocument();
    expect(screen.getByText("preserved")).toBeInTheDocument();
  });
});
