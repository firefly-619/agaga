import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { ToolItem } from "../lib/api";
import { ToolHubPage } from "./ToolHubPage";

const TOOLS: ToolItem[] = [
  {
    tool_id: "ui_preview",
    title: "UI Preview",
    description: "Inspect the renderer result.",
    kind: "embedded_url",
    group: "preview",
    surface: "embedded",
    sort_order: 10,
    url: "http://127.0.0.1:4173/ui-preview",
    available: true,
  },
  {
    tool_id: "local_sim",
    title: "Local Simulation",
    description: "Runs through the existing command chain.",
    kind: "native_command",
    group: "runtime",
    surface: "native",
    sort_order: 50,
    availability_reason: "Copies the command route instead of rendering inline.",
    command: ["python", "-m", "app.cli.local_graph_sim"],
    available: true,
  },
  {
    tool_id: "collage_preview",
    title: "Collage Preview",
    description: "Migration placeholder for the local collage preview route.",
    kind: "native_hint",
    group: "preview",
    surface: "planned",
    sort_order: 30,
    availability_reason: "Route notes are preserved until the native preview is wired.",
    available: false,
  },
];

describe("ToolHubPage", () => {
  it("renders grouped tools and the selected embedded deck", () => {
    render(
      <ToolHubPage
        tools={TOOLS}
        activeToolId="ui_preview"
        onSelectTool={vi.fn()}
        onActionTool={vi.fn()}
      />,
    );

    expect(screen.getByTestId("tool-hub-page")).toBeInTheDocument();
    expect(screen.getByText("Workshop Dashboard")).toBeInTheDocument();
    expect(screen.getAllByText("预览界面").length).toBeGreaterThan(0);
    expect(screen.getAllByText("运行链路").length).toBeGreaterThan(0);
    expect(screen.getByTestId("tool-hub-frame")).toHaveAttribute("title", "UI Preview");
    expect(screen.getByTestId("tool-hub-deck")).toBeInTheDocument();
    expect(screen.getByTestId("tool-hub-overview-strip")).toBeInTheDocument();
    expect(screen.getByTestId("tool-hub-command-log")).toHaveTextContent("active=ui_preview");
    expect(screen.getByText("Planned / Notes")).toBeInTheDocument();
  });

  it("renders native and planned tool deck states without treating them as broken", () => {
    const { rerender } = render(
      <ToolHubPage
        tools={TOOLS}
        activeToolId="local_sim"
        onSelectTool={vi.fn()}
        onActionTool={vi.fn()}
      />,
    );

    expect(screen.getByText("This route launches outside the embedded deck.")).toBeInTheDocument();
    expect(screen.getByTestId("tool-hub-command-log")).toHaveTextContent("active=local_sim");

    rerender(
      <ToolHubPage
        tools={TOOLS}
        activeToolId="collage_preview"
        onSelectTool={vi.fn()}
        onActionTool={vi.fn()}
      />,
    );

    expect(screen.getByText("This migration route is tracked; it is not a broken tool.")).toBeInTheDocument();
    expect(screen.getAllByText("Route notes are preserved until the native preview is wired.").length).toBeGreaterThan(0);
  });
});
