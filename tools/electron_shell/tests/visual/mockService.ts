import type { Page, Route } from "@playwright/test";

const graphDocument = {
  graph_id: "demo_graph",
  graph_name: "Demo Blueprint",
  description: "用于视觉回归的蓝图。",
  nodes: [
    {
      id: "node_1",
      title: "Evaluate Threat",
      category: "Combat",
      pos: [0, 0],
      inputs: ["target_entity", "threat_level"],
      outputs: ["done"],
      node_def_ref: { kind: "node", key: "combat.evaluate_threat" },
      input_constants: { threat_level: 42 },
      effective_input_types: { target_entity: "Entity", threat_level: "Float" },
      effective_output_types: { done: "Flow" },
      custom_comment: "发布前检查威胁分数。",
      inline_comment: "hot path",
    },
    {
      id: "node_2",
      title: "Apply Result",
      category: "Combat",
      pos: [320, 90],
      inputs: ["in"],
      outputs: [],
      node_def_ref: { kind: "node", key: "combat.apply_result" },
      input_constants: {},
      effective_input_types: { in: "Flow" },
      effective_output_types: {},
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
};

const session = {
  ok: true,
  workspace_root: "D:/xiaowang/Ayaya_Miliastra_Editor-main",
  current_package_id: "demo",
  current_package_name: "Demo Package",
  current_mode: "template",
  packages: [{ package_id: "demo", name: "Demo Package", is_global_view: false }],
  available_modes: [
    { id: "template", index: 0, label: "模板" },
    { id: "graph_editor", index: 8, label: "蓝图编辑器" },
  ],
};

const routes: Record<string, unknown> = {
  "/api/v1/session": session,
  "/api/v1/resources/summary": {
    ok: true,
    current_package_id: "demo",
    current_package_name: "Demo Package",
    summary: {
      templates: 4,
      instances: 8,
      graphs: 2,
      player_templates: 1,
      player_classes: 2,
      skills: 6,
      items: 10,
      signals: 3,
      ui_layouts: 2,
    },
  },
  "/api/v1/resources/graphs": {
    ok: true,
    current_package_id: "demo",
    items: [
      {
        graph_id: "demo_graph",
        name: "Demo Blueprint",
        graph_type: "server",
        description: "用于视觉回归的图编辑路径。",
        folder_path: "graphs/demo",
        owner_root: "demo",
        is_shared: false,
      },
    ],
  },
  "/api/v1/tools": {
    ok: true,
    tools: [
      {
        tool_id: "ui_preview",
        title: "UI 预览",
        description: "查看当前 renderer 输出。",
        kind: "embedded_url",
        group: "preview",
        surface: "embedded",
        sort_order: 10,
        url: "about:blank",
        available: true,
      },
      {
        tool_id: "local_sim",
        title: "本地测试",
        description: "沿用现有本地测试命令链路。",
        kind: "native_command",
        group: "runtime",
        surface: "native",
        sort_order: 50,
        availability_reason: "复制命令进入现有本地链路。",
        command: ["python", "-m", "app.cli.local_graph_sim", "--help"],
        available: true,
      },
    ],
  },
  "/api/v1/publish/jobs": {
    ok: true,
    jobs: [
      {
        job_id: "job_1",
        graph_id: "demo_graph",
        mode: "compile-inject",
        created_at: "2026-04-28T00:00:00+00:00",
        updated_at: "2026-04-28T00:01:00+00:00",
        status: "running",
        diagnostics: ["One branch is still disconnected."],
        logs: ["SYS: Initiating compilation for target node network."],
      },
    ],
  },
  "/api/v1/inspectors/graph?graph_id=demo_graph": {
    ok: true,
    graph_id: "demo_graph",
    name: "Demo Blueprint",
    graph_type: "server",
    node_count: 2,
    edge_count: 1,
    reference_count: 0,
    variable_count: 0,
    owner_root: "demo",
    is_shared: false,
    references: [],
  },
  "/api/v1/graphs/demo_graph/document": {
    ok: true,
    graph_id: "demo_graph",
    name: "Demo Blueprint",
    graph_type: "server",
    description: "用于视觉回归的图编辑路径。",
    folder_path: "graphs/demo",
    owner_root: "demo",
    is_shared: false,
    document_mtime: 1,
    document: graphDocument,
    references: [],
    viewport: { x: 20, y: 20, zoom: 0.75 },
    selection: { node_ids: ["node_1"], edge_ids: [], focus_node_id: "node_1", focus_edge_id: "" },
    capabilities: { can_edit: true, can_save: true, can_auto_layout: true },
  },
  "/api/v1/graphs/demo_graph/validation": {
    ok: true,
    graph_id: "demo_graph",
    issue_count: 1,
    issues: ["One branch is still disconnected."],
    issue_details: [
      {
        message: "One branch is still disconnected.",
        severity: "warning",
        graph_id: "demo_graph",
        node_id: "node_1",
      },
    ],
  },
  "/api/v1/migration/status": {
    ok: true,
    strategy: {
      visual_gate: "archived_stitch_visual_baseline",
      pyqt_rollout: "companion_preserved",
      source_of_truth: "genshin_ts_review_workspace",
    },
    stitch_screens: [],
    api_surfaces: [],
    view_modes: [],
  },
};

export async function mockElectronService(page: Page) {
  await page.route("http://127.0.0.1:17911/**", async (route: Route) => {
    const url = new URL(route.request().url());
    const key = `${url.pathname}${url.search}`;
    const payload = routes[key] ?? routes[url.pathname];
    if (!payload) {
      await route.fulfill({ status: 404, contentType: "application/json", body: JSON.stringify({ detail: key }) });
      return;
    }
    await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(payload) });
  });
}
