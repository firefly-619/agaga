import { render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { normalizeServiceUrl, StartupConnectionScreen } from "../App";
import type { GraphInspectorPayload, SessionMode, SessionPackage, ToolItem, ValidationPayload } from "../lib/api";
import { ServiceConfigurationPage } from "../pages/ServiceConfigurationPage";
import { GraphRow } from "./GraphRow";
import { InspectorPane } from "./InspectorPane";
import { NavigationRail } from "./NavigationRail";
import { ToolCard } from "./ToolCard";

const PACKAGES: SessionPackage[] = [
  {
    package_id: "demo",
    name: "Demo Package",
    is_global_view: false,
  },
];

const MODES: SessionMode[] = [
  {
    id: "template",
    index: 0,
    label: "Template",
  },
];

const TOOL: ToolItem = {
  tool_id: "ui_preview",
  title: "UI Preview",
  description: "Inspect the renderer result.",
  kind: "embedded_url",
  group: "preview",
  surface: "embedded",
  sort_order: 10,
  url: "http://127.0.0.1:4173/ui-preview",
  available: true,
};

const GRAPH_INSPECTOR: GraphInspectorPayload = {
  ok: true,
  graph_id: "demo_graph",
  name: "Demo Blueprint",
  graph_type: "server",
  node_count: 8,
  edge_count: 13,
  reference_count: 2,
  variable_count: 4,
  owner_root: "demo",
  is_shared: false,
  references: [],
};

const VALIDATION: ValidationPayload = {
  ok: true,
  graph_id: "demo_graph",
  issue_count: 1,
  issues: ["One execution branch is still disconnected."],
  issue_details: [
    {
      message: "One execution branch is still disconnected.",
      severity: "warning",
      graph_id: "demo_graph",
      node_id: "node_1",
    },
  ],
};

const EDITOR_SESSION = {
  graphId: "demo_graph",
  graphName: "Demo Blueprint",
  draftDocument: null,
  documentMtime: 1,
  selection: {
    node_ids: ["node_1"],
    edge_ids: [],
    focus_node_id: "node_1",
    focus_edge_id: "",
  },
  focusedNode: {
    id: "node_1",
    title: "Evaluate Threat",
    category: "Combat",
    pos: [0, 0] as [number, number],
    inputs: ["target_entity", "threat_level"],
    outputs: ["done"],
    node_def_ref: {
      kind: "node",
      key: "combat.evaluate_threat",
    },
    input_constants: {
      threat_level: 42,
    },
    custom_comment: "Review threat score before publish.",
    inline_comment: "hot path",
  },
  focusedEdge: null,
  saveState: "dirty" as const,
  issueCount: 1,
  validationIssues: VALIDATION.issue_details,
  hasUnsavedChanges: true,
  errorMessage: "",
  nodeCatalog: null,
};

describe("shell visual smoke", () => {
  it("renders active navigation rail state", () => {
    render(
      <NavigationRail
        currentPackageName="Demo Package"
        currentPackageId="demo"
        packages={PACKAGES}
        currentMode="template"
        modes={MODES}
        activeToolId=""
        activePath="/workspace"
        tools={[TOOL]}
        onPackageChange={vi.fn()}
        onModeSelect={vi.fn()}
        onWorkspaceSelect={vi.fn()}
        onServiceSelect={vi.fn()}
        onMigrationSelect={vi.fn()}
        onToolSelect={vi.fn()}
        onToolHubSelect={vi.fn()}
      />,
    );

    expect(screen.getByTestId("nav-workspace")).toHaveClass("is-active");
  });

  it("renders a preview tool card with the primary action", () => {
    render(<ToolCard tool={TOOL} active={true} onSelect={vi.fn()} onAction={vi.fn()} />);

    expect(screen.getByTestId("tool-card-ui_preview")).toHaveClass("tool-surface-card--preview");
    expect(screen.getByRole("button", { name: "打开工具" })).toBeInTheDocument();
  });

  it("renders graph card primary actions", () => {
    render(
      <GraphRow
        graph={{
          graph_id: "demo_graph",
          name: "Demo Blueprint",
          graph_type: "server",
          description: "Used to verify the graph row call to action.",
          is_shared: false,
        }}
        active={true}
        busy={false}
        onSelect={vi.fn()}
        onOpen={vi.fn()}
        onPublish={vi.fn()}
      />,
    );

    expect(screen.getByRole("button", { name: "编译并注入" })).toBeInTheDocument();
    expect(screen.getByTestId("graph-row-demo_graph")).toHaveClass("graph-row--server");
  });

  it("renders inspector summary hero", () => {
    render(<InspectorPane graphInspector={GRAPH_INSPECTOR} graphValidation={VALIDATION} selectedTool={null} />);

    expect(screen.getByTestId("inspector-pane")).toBeInTheDocument();
    expect(screen.getByText("Demo Blueprint")).toBeInTheDocument();
    expect(screen.getByText("核心指标")).toBeInTheDocument();
  });

  it("renders selected node inspector detail", () => {
    render(
      <InspectorPane
        graphInspector={GRAPH_INSPECTOR}
        graphValidation={VALIDATION}
        editorSession={EDITOR_SESSION}
        selectedTool={null}
      />,
    );

    expect(screen.getByTestId("node-inspector-detail")).toBeInTheDocument();
    expect(screen.getByDisplayValue("Evaluate Threat")).toBeInTheDocument();
    expect(screen.getByText(/combat\.evaluate_threat/)).toBeInTheDocument();
    expect(screen.getByText("target_entity, threat_level")).toBeInTheDocument();
  });

  it("renders selected edge inspector detail", () => {
    render(
      <InspectorPane
        graphInspector={GRAPH_INSPECTOR}
        graphValidation={VALIDATION}
        editorSession={{
          ...EDITOR_SESSION,
          focusedNode: null,
          focusedEdge: {
            id: "edge_1",
            src_node: "node_1",
            src_port: "done",
            dst_node: "node_2",
            dst_port: "in",
          },
        }}
        selectedTool={null}
      />,
    );

    expect(screen.getByTestId("edge-inspector-detail")).toBeInTheDocument();
    expect(screen.getByText("done")).toBeInTheDocument();
    expect(screen.getByText("in")).toBeInTheDocument();
  });

  it("renders the service inspector state", () => {
    render(
      <InspectorPane
        selectedTool={null}
        serviceContext={{
          serviceUrl: "http://127.0.0.1:8765",
          connectionState: "online",
          statusText: "Service online.",
        }}
      />,
    );

    expect(screen.getByText("服务检查器")).toBeInTheDocument();
    expect(screen.getByText("http://127.0.0.1:8765")).toBeInTheDocument();
  });

  it("renders the service configuration startup screen", () => {
    render(
      <StartupConnectionScreen
        endpointValue="127.0.0.1:8765"
        onEndpointChange={vi.fn()}
        onConnect={vi.fn()}
      />,
    );

    expect(screen.getByTestId("startup-screen")).toBeInTheDocument();
    expect(screen.getByTestId("service-configuration")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "连接服务" })).toBeInTheDocument();
  });

  it("normalizes manual service endpoints", () => {
    expect(normalizeServiceUrl("127.0.0.1:8765/")).toBe("http://127.0.0.1:8765");
    expect(normalizeServiceUrl("https://localhost:9000/")).toBe("https://localhost:9000");
  });

  it("renders the connected service configuration page", () => {
    render(
      <ServiceConfigurationPage
        serviceUrl="http://127.0.0.1:8765"
        connectionState="online"
        statusText="Service online."
        recentEvents={[]}
        onServiceUrlChange={vi.fn()}
        session={{
          ok: true,
          workspace_root: "D:/xiaowang",
          current_package_id: "demo",
          current_package_name: "Demo Package",
          current_mode: "template",
          packages: PACKAGES,
          available_modes: MODES,
        }}
      />,
    );

    expect(screen.getByTestId("service-configuration-page")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "应用端点" })).toBeInTheDocument();
    expect(screen.getByText("运行边界")).toBeInTheDocument();
  });
});
