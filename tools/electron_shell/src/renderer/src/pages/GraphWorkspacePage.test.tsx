import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import type { GraphDocumentPayload, PublishJob, ValidationPayload } from "../lib/api";
import { GraphWorkspacePage } from "./GraphWorkspacePage";

vi.mock("../components/graph/GraphWorkspaceCanvas", () => ({
  GraphWorkspaceCanvas: () => <div data-testid="graph-workspace-canvas">Mock Canvas</div>,
  cloneDocument: <T,>(value: T) => JSON.parse(JSON.stringify(value)) as T,
  nextEntityId: () => "node_99",
  appendConnection: <T,>(value: T) => value,
}));

const GRAPH_DOCUMENT: GraphDocumentPayload = {
  ok: true,
  graph_id: "demo_graph",
  name: "Demo Blueprint",
  graph_type: "server",
  description: "Used to verify the in-shell workspace canvas.",
  folder_path: "graphs/demo",
  owner_root: "demo",
  is_shared: false,
  document_mtime: 1,
  document: {
    graph_id: "demo_graph",
    graph_name: "Demo Blueprint",
    description: "Used to verify the in-shell workspace canvas.",
    nodes: [
      {
        id: "node_1",
        title: "Source",
        category: "Execution",
        pos: [0, 0],
        inputs: [],
        outputs: ["done"],
      },
      {
        id: "node_2",
        title: "Target",
        category: "Execution",
        pos: [320, 60],
        inputs: ["in"],
        outputs: [],
      },
    ],
    edges: [
      {
        id: "edge_1",
        src_node: "node_1",
        src_port: "done",
        dst_node: "node_2",
        dst_port: "in",
      },
    ],
    metadata: {},
    graph_variables: [],
    basic_blocks: [],
  },
  references: [],
  viewport: {
    x: 0,
    y: 0,
    zoom: 0.8,
  },
  selection: {
    node_ids: [],
    edge_ids: [],
  },
  capabilities: {
    can_edit: true,
    can_save: true,
    can_auto_layout: true,
  },
};

const VALIDATION: ValidationPayload = {
  ok: true,
  graph_id: "demo_graph",
  issue_count: 1,
  issues: ["One branch is still disconnected."],
  issue_details: [
    {
      message: "One branch is still disconnected.",
      severity: "warning",
      graph_id: "demo_graph",
      node_id: "node_2",
    },
  ],
};

const PUBLISH_JOBS: PublishJob[] = [
  {
    job_id: "job_1",
    graph_id: "demo_graph",
    mode: "compile-inject",
    created_at: "2026-03-26T00:00:00+00:00",
    updated_at: "2026-03-26T00:01:00+00:00",
    status: "running",
    diagnostics: ["One branch is still disconnected."],
    logs: ["SYS: Initiating compilation for target node network."],
  },
];

describe("GraphWorkspacePage", () => {
  it("renders the in-shell graph canvas controls", () => {
    const compileProject = vi.fn();

    render(
      <GraphWorkspacePage
        summary={{ graphs: 2, templates: 1 }}
        graphs={[
          {
            graph_id: "demo_graph",
            name: "Demo Blueprint",
            graph_type: "server",
            description: "Used to verify the graph row call to action.",
            is_shared: false,
          },
        ]}
        selectedGraphId="demo_graph"
        graphDocument={GRAPH_DOCUMENT}
        graphValidation={VALIDATION}
        pendingFocusTarget={null}
        graphKeyword=""
        onKeywordChange={vi.fn()}
        onSelectGraph={vi.fn()}
        onFocusGraph={vi.fn()}
        onSaveDocument={vi.fn().mockResolvedValue({
          ok: true,
          graph_id: "demo_graph",
          saved_at: "2026-03-26T00:00:00+00:00",
          document_mtime: 1,
          document: GRAPH_DOCUMENT.document,
          validation: VALIDATION,
        })}
        onAutoLayoutDocument={vi.fn().mockResolvedValue(GRAPH_DOCUMENT)}
        onLoadNodeCatalog={vi.fn().mockResolvedValue({
          ok: true,
          graph_id: "demo_graph",
          categories: [],
          items: [],
        })}
        onReloadGraphDocument={vi.fn().mockResolvedValue(undefined)}
        onPublishGraph={vi.fn()}
        busy={false}
        autoLayoutPending={false}
        publishJobs={PUBLISH_JOBS}
        onRevealPath={vi.fn()}
        onSessionSnapshotChange={vi.fn()}
        onSessionBridgeChange={vi.fn()}
        gstsStatus={{
          ok: true,
          strategy: {
            source_of_truth: "genshin_ts_typescript",
            review_mode: "overlay_only_v1",
            writeback: "disabled_v1",
            pyqt_parallel: "preserved_companion",
            publish_chain: [
              "export_to_gsts_ir",
              "run_compile_inject",
              "tools/gsts_bridge/run_gsts_bridge.mjs",
            ],
          },
          bridge: {
            package_dir: "tools/gsts_bridge",
            script_path: "tools/gsts_bridge/run_gsts_bridge.mjs",
            script_exists: true,
            package_json_path: "tools/gsts_bridge/package.json",
            package_json_exists: true,
            package_lock_exists: true,
            node_modules_present: true,
            package_name: "gsts-bridge",
            genshin_ts_version: "0.1.6",
          },
          scan: {
            workspace_root: "D:/xiaowang/Ayaya_Miliastra_Editor-main",
            scan_roots: ["D:/xiaowang/Ayaya_Miliastra_Editor-main"],
            skip_dirs: ["node_modules", ".git"],
            max_scan_dirs: 1600,
            max_projects: 48,
            max_artifacts: 240,
          },
          counts: {
            projects: 1,
            artifacts: 1,
          },
        }}
        gstsProjects={[
          {
            project_id: "logic",
            name: "logic",
            root_path: "D:/xiaowang/logic",
            relative_path: "logic",
            config_path: "D:/xiaowang/logic/gsts.config.ts",
            config_relative_path: "logic/gsts.config.ts",
            out_dir: "D:/xiaowang/logic/dist",
            out_dir_relative_path: "logic/dist",
            out_dir_source: "gsts_config",
            entry_count: 2,
            entries: [
              {
                source_id: "src/main.ts",
                path: "D:/xiaowang/logic/src/main.ts",
                relative_path: "logic/src/main.ts",
                size_bytes: 1280,
                modified_time: 1,
              },
            ],
            status: "ready",
            diagnostics: [],
          },
        ]}
        selectedGstsSource={{ projectId: "logic", sourceId: "src/main.ts" }}
        gstsSourceDetail={{
          ok: true,
          workspace_root: "D:/xiaowang/Ayaya_Miliastra_Editor-main",
          project: {
            project_id: "logic",
            name: "logic",
            root_path: "D:/xiaowang/logic",
            relative_path: "logic",
            config_path: "D:/xiaowang/logic/gsts.config.ts",
            config_relative_path: "logic/gsts.config.ts",
            out_dir: "D:/xiaowang/logic/dist",
            out_dir_relative_path: "logic/dist",
            out_dir_source: "gsts_config",
            entry_count: 2,
            entries: [
              {
                source_id: "src/main.ts",
                path: "D:/xiaowang/logic/src/main.ts",
                relative_path: "logic/src/main.ts",
                size_bytes: 1280,
                modified_time: 1,
              },
            ],
            status: "ready",
            diagnostics: [],
          },
          source: {
            source_id: "src/main.ts",
            path: "D:/xiaowang/logic/src/main.ts",
            relative_path: "logic/src/main.ts",
            size_bytes: 1280,
            modified_time: 1,
          },
          detail: {
            format: "typescript",
            encoding: "utf-8",
            truncated: false,
            preview: "import { gsts } from 'genshin-ts';\nexport function gstsServerMain() { return gsts.f.variable.get('x'); }",
            preview_bytes: 110,
            preview_characters: 110,
            line_count: 2,
            summary: {
              format: "typescript",
              import_count: 1,
              export_count: 1,
              gsts_call_count: 1,
              server_symbol_count: 1,
            },
          },
        }}
        gstsSourceDetailPending={false}
        onSelectGstsSource={vi.fn()}
        gstsArtifacts={[
          {
            artifact_id: "logic/dist/demo.gia",
            project_id: "logic",
            type: "gia",
            path: "D:/xiaowang/logic/dist/demo.gia",
            relative_path: "logic/dist/demo.gia",
            size_bytes: 2048,
            modified_time: 1,
          },
        ]}
        selectedGstsArtifactId="logic/dist/demo.gia"
        gstsArtifactDetail={{
          ok: true,
          workspace_root: "D:/xiaowang/Ayaya_Miliastra_Editor-main",
          artifact: {
            artifact_id: "logic/dist/demo.gia",
            project_id: "logic",
            type: "gia",
            path: "D:/xiaowang/logic/dist/demo.gia",
            relative_path: "logic/dist/demo.gia",
            size_bytes: 2048,
            modified_time: 1,
          },
          project: {
            project_id: "logic",
            name: "logic",
            root_path: "D:/xiaowang/logic",
            relative_path: "logic",
            config_path: "D:/xiaowang/logic/gsts.config.ts",
            config_relative_path: "logic/gsts.config.ts",
            out_dir: "D:/xiaowang/logic/dist",
            out_dir_relative_path: "logic/dist",
            out_dir_source: "gsts_config",
            entry_count: 2,
            entries: [],
            status: "ready",
            diagnostics: [],
          },
          detail: {
            format: "binary",
            encoding: "hex",
            truncated: false,
            preview: "47 49 41 00",
            preview_bytes: 4,
            preview_characters: 11,
            line_count: 0,
            summary: {
              format: "binary",
              type: "gia",
              hex_preview_bytes: 4,
            },
          },
        }}
        gstsArtifactDetailPending={false}
        onSelectGstsArtifact={vi.fn()}
        gstsCompileJobs={[
          {
            job_id: "compile_1",
            project_id: "logic",
            project_name: "logic",
            root_path: "D:/xiaowang/logic",
            config_path: "D:/xiaowang/logic/gsts.config.ts",
            out_dir: "D:/xiaowang/logic/dist",
            command: ["node", "tools/gsts_bridge/node_modules/genshin-ts/bin/gsts.mjs", "-c", "gsts.config.ts", "--noinject"],
            created_at: "2026-03-26T00:00:00+00:00",
            updated_at: "2026-03-26T00:01:00+00:00",
            status: "completed",
            mode: "compile-only",
            noinject: true,
            exit_code: 0,
            logs: ["Wrote dist/demo.gs.ts"],
            diagnostics: [],
            artifacts: [
              {
                artifact_id: "logic/dist/demo.gia",
                project_id: "logic",
                type: "gia",
                path: "D:/xiaowang/logic/dist/demo.gia",
                relative_path: "logic/dist/demo.gia",
                size_bytes: 2048,
                modified_time: 1,
              },
            ],
          },
        ]}
        gstsCompilePending={false}
        onCompileGstsProject={compileProject}
        tools={[
          {
            tool_id: "ui_preview",
            title: "UI Preview",
            kind: "embedded_url",
            group: "preview",
            surface: "embedded",
            sort_order: 10,
            available: true,
          },
          {
            tool_id: "collage_preview",
            title: "Collage Preview",
            kind: "native_hint",
            group: "preview",
            surface: "planned",
            sort_order: 30,
            available: false,
          },
        ]}
        onOpenTool={vi.fn()}
      />,
    );

    expect(screen.getByTestId("workspace-page")).toBeInTheDocument();
    expect(screen.getByTestId("graph-review-studio")).toHaveTextContent("TypeScript is the logic source");
    expect(screen.getByTestId("graph-review-strip")).toHaveTextContent("genshin-ts 0.1.6");
    expect(screen.getByTestId("graph-review-grid")).toHaveTextContent("gsts.config.ts");
    expect(screen.getByTestId("graph-review-grid")).toHaveTextContent("src/main.ts");
    expect(screen.getByTestId("graph-review-source-detail")).toHaveTextContent("gsts_call_count");
    expect(screen.getByTestId("graph-review-source-detail")).toHaveTextContent("gstsServerMain");
    expect(screen.getByTestId("graph-review-artifact-detail")).toHaveTextContent("hex_preview_bytes");
    expect(screen.getByTestId("graph-review-artifact-detail")).toHaveTextContent("47 49 41 00");
    expect(screen.getByTestId("graph-review-compile-jobs")).toHaveTextContent("compile-only");
    expect(screen.getByTestId("graph-review-compile-jobs")).toHaveTextContent("--noinject");
    fireEvent.click(screen.getByRole("button", { name: "Compile logic" }));
    expect(compileProject).toHaveBeenCalledWith("logic");
    expect(screen.getByTestId("graph-review-toolbelt")).toHaveTextContent("Collage Preview");
    expect(screen.getByTestId("graph-workspace-canvas")).toBeInTheDocument();
    expect(screen.getByText("Mock Canvas")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "打开画布" })).toBeInTheDocument();
    expect(screen.getByTestId("workspace-command-strip")).toHaveTextContent("1 个问题");
    expect(screen.getByTestId("workspace-publish-jobs")).toBeInTheDocument();
    expect(screen.getByTestId("publish-console")).toHaveTextContent("demo_graph / running");
    expect(screen.getByText("流水线状态、诊断、日志和产物定位都跟随壳体原生编辑会话。")).toBeInTheDocument();
  });
});
