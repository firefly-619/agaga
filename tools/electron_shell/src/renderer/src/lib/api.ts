export type SessionMode = {
  id: string;
  index: number;
  label: string;
};

export type SessionPackage = {
  package_id: string;
  name: string;
  description?: string;
  updated_at?: string;
  is_global_view: boolean;
};

export type SessionPayload = {
  ok: boolean;
  workspace_root: string;
  current_package_id: string;
  current_package_name: string;
  current_mode: string;
  packages: SessionPackage[];
  available_modes: SessionMode[];
};

export type ResourceSummaryPayload = {
  ok: boolean;
  current_package_id: string;
  current_package_name: string;
  summary: Record<string, number>;
};

export type GraphItem = {
  graph_id: string;
  name: string;
  graph_type: string;
  description?: string;
  folder_path?: string;
  owner_root?: string;
  is_shared: boolean;
  modified_time?: string | number | null;
};

export type GraphListPayload = {
  ok: boolean;
  current_package_id: string;
  items: GraphItem[];
};

export type GraphDocumentNode = {
  id: string;
  title: string;
  category: string;
  pos: [number, number];
  inputs: string[];
  outputs: string[];
  node_def_ref?: {
    kind: string;
    key: string;
  } | null;
  composite_id?: string;
  effective_input_types?: Record<string, string>;
  effective_output_types?: Record<string, string>;
  input_constants?: Record<string, unknown>;
  source_lineno?: number;
  source_end_lineno?: number;
  is_virtual_pin?: boolean;
  virtual_pin_index?: number;
  virtual_pin_type?: string;
  is_virtual_pin_input?: boolean;
  custom_var_names?: Record<string, string>;
  custom_comment?: string;
  inline_comment?: string;
  is_data_node_copy?: boolean;
  original_node_id?: string;
  copy_block_id?: string;
};

export type GraphDocumentEdge = {
  id: string;
  src_node: string;
  src_port: string;
  dst_node: string;
  dst_port: string;
};

export type GraphDocument = {
  graph_id: string;
  graph_name: string;
  description?: string;
  event_flow_order?: string[];
  event_flow_titles?: string[];
  event_flow_comments?: Record<string, string>;
  preserve_formatting?: boolean;
  nodes: GraphDocumentNode[];
  edges: GraphDocumentEdge[];
  graph_variables?: Array<Record<string, unknown>>;
  metadata?: Record<string, unknown>;
  basic_blocks?: Array<{
    nodes: string[];
    color: string;
    alpha: number;
    order_index: number;
  }>;
};

export type GraphViewportState = {
  x: number;
  y: number;
  zoom: number;
};

export type GraphSelectionState = {
  node_ids: string[];
  edge_ids: string[];
  focus_node_id?: string;
  focus_edge_id?: string;
};

export type GraphFocusRequest = {
  graph_id: string;
  node_id?: string;
  edge_id?: string;
  source_node_id?: string;
  target_node_id?: string;
  package_id?: string;
  origin: string;
  source_mode?: string;
  read_only?: boolean;
};

export type GraphFocusEventPayload = {
  graph_id: string;
  selection: GraphSelectionState;
  viewport: GraphViewportState;
  origin?: string;
  source_mode?: string;
  package_id?: string;
  read_only?: boolean;
};

export type GraphFocusResponse = {
  ok: boolean;
  graph_id: string;
  selection: GraphSelectionState;
  viewport: GraphViewportState;
  request: GraphFocusRequest;
};

export type GraphDocumentPayload = {
  ok: boolean;
  graph_id: string;
  name: string;
  graph_type: string;
  description?: string;
  folder_path?: string;
  owner_root?: string;
  is_shared: boolean;
  document_mtime?: number | null;
  document: GraphDocument;
  references: Array<{
    entity_type: string;
    entity_id: string;
    entity_name: string;
    package_id: string;
  }>;
  viewport: GraphViewportState;
  selection: GraphSelectionState;
  capabilities: {
    can_edit: boolean;
    can_save: boolean;
    can_auto_layout: boolean;
  };
};

export type ToolItem = {
  tool_id: string;
  title: string;
  description?: string;
  kind: "embedded_url" | "external_url" | "native_command" | "native_hint" | string;
  group?: string;
  surface?: "embedded" | "external" | "native" | "planned" | string;
  sort_order?: number;
  availability_reason?: string;
  url?: string;
  command?: string[];
  available: boolean;
};

export type ToolsPayload = {
  ok: boolean;
  tools: ToolItem[];
};

export type GraphInspectorPayload = {
  ok: boolean;
  graph_id: string;
  name: string;
  graph_type: string;
  node_count: number;
  edge_count: number;
  reference_count: number;
  variable_count: number;
  owner_root?: string;
  is_shared: boolean;
  references: Array<{
    entity_type: string;
    entity_id: string;
    entity_name: string;
    package_id: string;
  }>;
};

export type ValidationPayload = {
  ok: boolean;
  graph_id: string;
  issue_count: number;
  issues: string[];
  issue_details: GraphValidationIssue[];
};

export type GraphValidationIssue = {
  message: string;
  severity: string;
  graph_id: string;
  node_id?: string;
  edge_id?: string;
  source_node_id?: string;
  target_node_id?: string;
  owner_type?: string;
  owner_id?: string;
};

export type GraphNodeCatalogItem = {
  node_type_id: string;
  title: string;
  category: string;
  description?: string;
  search_fields: string[];
  scopes: string[];
  is_composite: boolean;
  composite_id?: string;
  node_def_ref: {
    kind: string;
    key: string;
  };
  inputs: Array<{
    name: string;
    type: string;
    has_default: boolean;
  }>;
  outputs: Array<{
    name: string;
    type: string;
  }>;
  default_node_seed: Omit<GraphDocumentNode, "id" | "pos" | "source_lineno" | "source_end_lineno">;
  auto_connect: {
    allowed: boolean;
    preferred_input?: string;
    preferred_output?: string;
  };
};

export type GraphNodeCatalogPayload = {
  ok: boolean;
  graph_id: string;
  categories: Array<{
    category: string;
    count: number;
  }>;
  items: GraphNodeCatalogItem[];
};

export type PublishJob = {
  job_id: string;
  graph_id: string;
  mode: string;
  created_at: string;
  updated_at: string;
  status: string;
  target_id?: number | null;
  gil_path?: string;
  ir_path?: string;
  gia_path?: string;
  gil_out_path?: string;
  report_path?: string;
  diagnostics: string[];
  logs: string[];
  error?: string;
};

export type PublishJobsPayload = {
  ok: boolean;
  jobs: PublishJob[];
};

export type PublishStartResponse = {
  ok: boolean;
  job: PublishJob;
};

export type GraphSaveResponse = {
  ok: boolean;
  graph_id: string;
  saved_at: string;
  document_mtime?: number | null;
  document: GraphDocument;
  validation: ValidationPayload;
};

export type ServiceEvent = {
  event_id: number;
  created_at: string;
  topic: string;
  payload: Record<string, unknown>;
};

export type MigrationStatusPayload = {
  ok: boolean;
  strategy: {
    visual_gate: string;
    pyqt_rollout: string;
    source_of_truth: string;
  };
  stitch_screens: Array<{
    id: string;
    route: string;
    reference: string;
    status: string;
  }>;
  api_surfaces: Array<{
    id: string;
    prefix: string;
    status: string;
  }>;
  view_modes: Array<{
    id: string;
    index: number;
    label: string;
    status: string;
    pyqt_parallel: boolean;
  }>;
};

export type GstsReviewStatusPayload = {
  ok: boolean;
  strategy: {
    source_of_truth: string;
    review_mode: string;
    writeback: string;
    pyqt_parallel: string;
    publish_chain: string[];
  };
  bridge: {
    package_dir: string;
    script_path: string;
    script_exists: boolean;
    package_json_path: string;
    package_json_exists: boolean;
    package_lock_exists: boolean;
    node_modules_present: boolean;
    package_name: string;
    genshin_ts_version: string;
  };
  scan: {
    workspace_root: string;
    scan_roots: string[];
    skip_dirs: string[];
    max_scan_dirs: number;
    max_projects: number;
    max_artifacts: number;
  };
  counts: {
    projects: number;
    artifacts: number;
  };
};

export type GstsProject = {
  project_id: string;
  name: string;
  version?: string;
  root_path: string;
  relative_path: string;
  config_path: string;
  config_relative_path: string;
  package_json_path?: string;
  out_dir: string;
  out_dir_relative_path: string;
  out_dir_source: string;
  entry_count: number;
  entries: Array<{
    source_id: string;
    path: string;
    relative_path: string;
    size_bytes?: number;
    modified_time?: number;
  }>;
  status: string;
  diagnostics: string[];
};

export type GstsSourceEntry = GstsProject["entries"][number];

export type GstsProjectsPayload = {
  ok: boolean;
  workspace_root: string;
  scan_roots: string[];
  projects: GstsProject[];
  count: number;
};

export type GstsArtifact = {
  artifact_id: string;
  project_id: string;
  type: "gs_ts" | "ir_json" | "gia" | string;
  path: string;
  relative_path: string;
  size_bytes: number;
  modified_time: number;
};

export type GstsArtifactsPayload = {
  ok: boolean;
  workspace_root: string;
  artifacts: GstsArtifact[];
  count: number;
};

export type GstsArtifactDetail = {
  format: string;
  encoding: string;
  truncated: boolean;
  preview: string;
  preview_bytes: number;
  preview_characters: number;
  line_count: number;
  summary: Record<string, unknown>;
};

export type GstsArtifactDetailPayload = {
  ok: boolean;
  workspace_root: string;
  artifact: GstsArtifact;
  project?: GstsProject | null;
  detail: GstsArtifactDetail;
};

export type GstsSourceDetail = {
  format: string;
  encoding: string;
  truncated: boolean;
  preview: string;
  preview_bytes: number;
  preview_characters: number;
  line_count: number;
  summary: Record<string, unknown>;
};

export type GstsSourceDetailPayload = {
  ok: boolean;
  workspace_root: string;
  project: GstsProject;
  source: GstsSourceEntry;
  detail: GstsSourceDetail;
};

export type GstsCompileJob = {
  job_id: string;
  project_id: string;
  project_name: string;
  root_path: string;
  config_path: string;
  out_dir: string;
  command: string[];
  created_at: string;
  updated_at: string;
  status: string;
  mode: string;
  noinject: boolean;
  exit_code?: number | null;
  logs: string[];
  diagnostics: string[];
  artifacts: GstsArtifact[];
  error?: string;
};

export type GstsCompileJobsPayload = {
  ok: boolean;
  jobs: GstsCompileJob[];
  count: number;
};

export type GstsCompileStartResponse = {
  ok: boolean;
  job: GstsCompileJob;
};

async function requestJson<T>(
  serviceUrl: string,
  endpoint: string,
  init?: RequestInit,
): Promise<T> {
  const response = await fetch(`${serviceUrl}${endpoint}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`${response.status} ${response.statusText}: ${detail}`);
  }

  return (await response.json()) as T;
}

export function toEventSocketUrl(serviceUrl: string): string {
  return serviceUrl.replace(/^http/i, "ws") + "/ws/events";
}

export function getSession(serviceUrl: string): Promise<SessionPayload> {
  return requestJson<SessionPayload>(serviceUrl, "/api/v1/session");
}

export function setCurrentPackage(serviceUrl: string, packageId: string): Promise<SessionPayload> {
  return requestJson<SessionPayload>(serviceUrl, "/api/v1/session/package", {
    method: "POST",
    body: JSON.stringify({ package_id: packageId }),
  });
}

export function setCurrentMode(serviceUrl: string, mode: string): Promise<SessionPayload> {
  return requestJson<SessionPayload>(serviceUrl, "/api/v1/session/mode", {
    method: "POST",
    body: JSON.stringify({ mode }),
  });
}

export function getResourceSummary(serviceUrl: string): Promise<ResourceSummaryPayload> {
  return requestJson<ResourceSummaryPayload>(serviceUrl, "/api/v1/resources/summary");
}

export function getGraphs(serviceUrl: string): Promise<GraphListPayload> {
  return requestJson<GraphListPayload>(serviceUrl, "/api/v1/resources/graphs");
}

export function getTools(serviceUrl: string): Promise<ToolsPayload> {
  return requestJson<ToolsPayload>(serviceUrl, "/api/v1/tools");
}

export function getGraphInspector(
  serviceUrl: string,
  graphId: string,
): Promise<GraphInspectorPayload> {
  const query = new URLSearchParams({ graph_id: graphId }).toString();
  return requestJson<GraphInspectorPayload>(serviceUrl, `/api/v1/inspectors/graph?${query}`);
}

export function getGraphValidation(
  serviceUrl: string,
  graphId: string,
): Promise<ValidationPayload> {
  return requestJson<ValidationPayload>(serviceUrl, `/api/v1/graphs/${graphId}/validation`);
}

export function getGraphDocument(
  serviceUrl: string,
  graphId: string,
): Promise<GraphDocumentPayload> {
  return requestJson<GraphDocumentPayload>(serviceUrl, `/api/v1/graphs/${graphId}/document`);
}

export function saveGraphDocument(
  serviceUrl: string,
  graphId: string,
  payload: {
    document: GraphDocument;
    document_mtime?: number | null;
  },
): Promise<GraphSaveResponse> {
  return requestJson<GraphSaveResponse>(serviceUrl, `/api/v1/graphs/${graphId}/document`, {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function autoLayoutGraphDocument(
  serviceUrl: string,
  graphId: string,
  payload?: {
    document: GraphDocument;
  },
): Promise<GraphDocumentPayload> {
  return requestJson<GraphDocumentPayload>(serviceUrl, `/api/v1/graphs/${graphId}/auto-layout`, {
    method: "POST",
    body: JSON.stringify(payload ?? {}),
  });
}

export function focusGraph(
  serviceUrl: string,
  graphId: string,
  payload: GraphFocusRequest,
): Promise<GraphFocusResponse> {
  return requestJson<GraphFocusResponse>(serviceUrl, `/api/v1/graphs/${graphId}/focus`, {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function getGraphNodeCatalog(
  serviceUrl: string,
  graphId: string,
): Promise<GraphNodeCatalogPayload> {
  return requestJson<GraphNodeCatalogPayload>(serviceUrl, `/api/v1/graphs/${graphId}/node-catalog`);
}

export function getPublishJobs(serviceUrl: string): Promise<PublishJobsPayload> {
  return requestJson<PublishJobsPayload>(serviceUrl, "/api/v1/publish/jobs");
}

export function getMigrationStatus(serviceUrl: string): Promise<MigrationStatusPayload> {
  return requestJson<MigrationStatusPayload>(serviceUrl, "/api/v1/migration/status");
}

export function getGstsReviewStatus(serviceUrl: string): Promise<GstsReviewStatusPayload> {
  return requestJson<GstsReviewStatusPayload>(serviceUrl, "/api/v1/gsts/status");
}

export function getGstsProjects(serviceUrl: string): Promise<GstsProjectsPayload> {
  return requestJson<GstsProjectsPayload>(serviceUrl, "/api/v1/gsts/projects");
}

export function getGstsSourceDetail(
  serviceUrl: string,
  projectId: string,
  sourceId: string,
): Promise<GstsSourceDetailPayload> {
  const query = new URLSearchParams({
    project_id: projectId,
    source_id: sourceId,
  }).toString();
  return requestJson<GstsSourceDetailPayload>(serviceUrl, `/api/v1/gsts/source-detail?${query}`);
}

export function getGstsArtifacts(serviceUrl: string): Promise<GstsArtifactsPayload> {
  return requestJson<GstsArtifactsPayload>(serviceUrl, "/api/v1/gsts/artifacts");
}

export function getGstsArtifactDetail(
  serviceUrl: string,
  artifactId: string,
): Promise<GstsArtifactDetailPayload> {
  const encodedArtifactId = artifactId.split("/").map(encodeURIComponent).join("/");
  return requestJson<GstsArtifactDetailPayload>(
    serviceUrl,
    `/api/v1/gsts/artifacts/${encodedArtifactId}`,
  );
}

export function getGstsCompileJobs(serviceUrl: string): Promise<GstsCompileJobsPayload> {
  return requestJson<GstsCompileJobsPayload>(serviceUrl, "/api/v1/gsts/compile/jobs");
}

export function getGstsCompileJob(
  serviceUrl: string,
  jobId: string,
): Promise<GstsCompileStartResponse> {
  return requestJson<GstsCompileStartResponse>(
    serviceUrl,
    `/api/v1/gsts/compile/jobs/${encodeURIComponent(jobId)}`,
  );
}

export function startGstsCompileJob(
  serviceUrl: string,
  projectId: string,
): Promise<GstsCompileStartResponse> {
  return requestJson<GstsCompileStartResponse>(serviceUrl, "/api/v1/gsts/compile/jobs", {
    method: "POST",
    body: JSON.stringify({ project_id: projectId }),
  });
}

export function startPublishJob(
  serviceUrl: string,
  payload: Record<string, unknown>,
): Promise<PublishStartResponse> {
  return requestJson<PublishStartResponse>(serviceUrl, "/api/v1/publish/jobs", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
