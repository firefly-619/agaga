import { useEffect, useMemo, useRef, useState } from "react";

import { summaryLabel } from "../appCopy";
import { GraphRow } from "../components/GraphRow";
import {
  GraphWorkspaceCanvas,
  cloneDocument,
  nextEntityId,
} from "../components/graph/GraphWorkspaceCanvas";
import type {
  GraphEditorSessionBridge,
  GraphEditorSessionSnapshot,
  GraphNodeInsertContext,
  GraphSaveState,
  PendingGraphFocusTarget,
} from "../components/graph/graphEditorSession";
import { PublishJobCard } from "../components/PublishJobCard";
import type {
  GraphDocument,
  GraphDocumentNode,
  GraphDocumentPayload,
  GraphFocusRequest,
  GstsArtifact,
  GstsArtifactDetailPayload,
  GstsCompileJob,
  GstsProject,
  GstsReviewStatusPayload,
  GstsSourceDetailPayload,
  GstsSourceEntry,
  GraphNodeCatalogItem,
  GraphNodeCatalogPayload,
  GraphSaveResponse,
  GraphItem,
  GraphSelectionState,
  PublishJob,
  ToolItem,
  ValidationPayload,
} from "../lib/api";

function emptySelection(): GraphSelectionState {
  return {
    node_ids: [],
    edge_ids: [],
    focus_node_id: "",
    focus_edge_id: "",
  };
}

function parseConstantValue(value: string): unknown {
  const trimmed = value.trim();
  if (!trimmed) {
    return "";
  }
  if (trimmed === "true") {
    return true;
  }
  if (trimmed === "false") {
    return false;
  }
  if (trimmed === "null") {
    return null;
  }
  if (/^-?\d+(\.\d+)?$/.test(trimmed)) {
    return Number(trimmed);
  }
  try {
    return JSON.parse(trimmed);
  } catch {
    return value;
  }
}

function sameDocument(left: GraphDocument | null, right: GraphDocument | null): boolean {
  return JSON.stringify(left) === JSON.stringify(right);
}

function saveStateLabel(saveState: GraphSaveState, hasUnsavedChanges: boolean): string {
  if (!hasUnsavedChanges && saveState === "clean") {
    return "干净";
  }
  return (
    {
      clean: "干净",
      dirty: "有未保存修改",
      saving: "保存中",
      save_error: "保存失败",
      conflict: "存在冲突",
      reloading: "重新加载中",
    }[saveState] ?? saveState.replaceAll("_", " ")
  );
}

function nextNodePosition(
  document: GraphDocument,
  selection: GraphSelectionState,
  context: GraphNodeInsertContext | null,
): [number, number] {
  if (context?.position) {
    return [Number(context.position.x), Number(context.position.y)];
  }
  const focusedNodeId = selection.focus_node_id ?? selection.node_ids?.[0] ?? "";
  const focusedNode = document.nodes.find((node) => node.id === focusedNodeId);
  if (focusedNode) {
    return [
      Number(focusedNode.pos?.[0] ?? 0) + 280,
      Number(focusedNode.pos?.[1] ?? 0),
    ];
  }
  return [120 + document.nodes.length * 24, 120 + document.nodes.length * 18];
}

function buildNodeFromCatalogItem(
  item: GraphNodeCatalogItem,
  document: GraphDocument,
  selection: GraphSelectionState,
  context: GraphNodeInsertContext | null,
): GraphDocumentNode {
  const seed = cloneDocument(item.default_node_seed);
  return {
    ...seed,
    id: nextEntityId(document, "node"),
    pos: nextNodePosition(document, selection, context),
    inputs: [...(seed.inputs ?? [])],
    outputs: [...(seed.outputs ?? [])],
    input_constants: { ...(seed.input_constants ?? {}) },
    effective_input_types: { ...(seed.effective_input_types ?? {}) },
    effective_output_types: { ...(seed.effective_output_types ?? {}) },
    custom_var_names: { ...(seed.custom_var_names ?? {}) },
    custom_comment: seed.custom_comment ?? "",
    inline_comment: seed.inline_comment ?? "",
  };
}

function buildAutoConnectedDocument(
  document: GraphDocument,
  newNode: GraphDocumentNode,
  item: GraphNodeCatalogItem,
  context: GraphNodeInsertContext | null,
) {
  const nextDocument = cloneDocument(document);
  nextDocument.nodes.push(newNode);
  let createdEdgeId = "";
  const connection = context?.connection;

  if (connection && item.auto_connect.allowed) {
    if (connection.kind === "source" && item.auto_connect.preferred_input) {
      createdEdgeId = nextEntityId(nextDocument, "edge");
      nextDocument.edges.push({
        id: createdEdgeId,
        src_node: connection.node_id,
        src_port: connection.port_name,
        dst_node: newNode.id,
        dst_port: item.auto_connect.preferred_input,
      });
    } else if (connection.kind === "target" && item.auto_connect.preferred_output) {
      createdEdgeId = nextEntityId(nextDocument, "edge");
      nextDocument.edges.push({
        id: createdEdgeId,
        src_node: newNode.id,
        src_port: item.auto_connect.preferred_output,
        dst_node: connection.node_id,
        dst_port: connection.port_name,
      });
    }
  }

  return {
    document: nextDocument,
    createdEdgeId,
  };
}

const REVIEW_TOOL_IDS = new Set(["ui_preview", "ui_workbench", "collage_preview", "effect_preview"]);

function reviewToolTitle(tool: ToolItem): string {
  const labels: Record<string, string> = {
    ui_preview: "Preview",
    ui_workbench: "UI Workbench",
    collage_preview: "Collage Preview",
    effect_preview: "Effect Preview",
  };
  return labels[tool.tool_id] ?? tool.title;
}

function artifactTypeLabel(type: string): string {
  return (
    {
      gs_ts: ".gs.ts",
      ir_json: "IR JSON",
      gia: ".gia",
    }[type] ?? type
  );
}

function compactPath(value: string): string {
  if (!value) {
    return "";
  }
  const parts = value.replaceAll("\\", "/").split("/");
  return parts.length > 3 ? parts.slice(-3).join("/") : value;
}

function formatArtifactSummaryValue(value: unknown): string {
  if (Array.isArray(value)) {
    return value.slice(0, 6).map(String).join(", ");
  }
  if (value === null || value === undefined) {
    return "";
  }
  if (typeof value === "object") {
    return JSON.stringify(value);
  }
  return String(value);
}

function formatModifiedTime(value: number): string {
  if (!Number.isFinite(value) || value <= 0) {
    return "unknown";
  }
  return new Date(value * 1000).toLocaleString();
}

function isCompileActive(status: string): boolean {
  return status === "queued" || status === "running";
}

function compileStatusTone(status?: string): "clean" | "warning" | "active" | "muted" {
  if (status === "completed") {
    return "clean";
  }
  if (status === "failed") {
    return "warning";
  }
  if (status === "queued" || status === "running") {
    return "active";
  }
  return "muted";
}

function compileStripClass(status?: string): string {
  const tone = compileStatusTone(status);
  if (tone === "clean") {
    return "is-clean";
  }
  if (tone === "warning") {
    return "is-warning";
  }
  return "";
}

export function GraphWorkspacePage(props: {
  summary: Record<string, number>;
  graphs: GraphItem[];
  selectedGraphId: string;
  graphDocument: GraphDocumentPayload | null;
  graphValidation?: ValidationPayload;
  pendingFocusTarget: PendingGraphFocusTarget | null;
  graphKeyword: string;
  onKeywordChange: (value: string) => void;
  onSelectGraph: (graphId: string) => void;
  onFocusGraph: (request: GraphFocusRequest) => void;
  onSaveDocument: (
    document: GraphDocument,
    documentMtime?: number | null,
  ) => Promise<GraphSaveResponse>;
  onAutoLayoutDocument: (document: GraphDocument) => Promise<GraphDocumentPayload>;
  onLoadNodeCatalog: (graphId: string) => Promise<GraphNodeCatalogPayload>;
  onReloadGraphDocument: (graphId: string) => Promise<void>;
  onPublishGraph: (graphId: string) => void;
  busy: boolean;
  autoLayoutPending: boolean;
  publishJobs: PublishJob[];
  onRevealPath: (targetPath: string) => void;
  onSessionSnapshotChange: (snapshot: GraphEditorSessionSnapshot) => void;
  onSessionBridgeChange: (bridge: GraphEditorSessionBridge | null) => void;
  gstsStatus?: GstsReviewStatusPayload;
  gstsProjects?: GstsProject[];
  selectedGstsSource?: { projectId: string; sourceId: string } | null;
  gstsSourceDetail?: GstsSourceDetailPayload | null;
  gstsSourceDetailPending?: boolean;
  onSelectGstsSource?: (selection: { projectId: string; sourceId: string }) => void;
  gstsArtifacts?: GstsArtifact[];
  selectedGstsArtifactId?: string;
  gstsArtifactDetail?: GstsArtifactDetailPayload | null;
  gstsArtifactDetailPending?: boolean;
  onSelectGstsArtifact?: (artifactId: string) => void;
  gstsCompileJobs?: GstsCompileJob[];
  gstsCompilePending?: boolean;
  onCompileGstsProject?: (projectId: string) => void;
  tools?: ToolItem[];
  onOpenTool?: (tool: ToolItem) => void;
}) {
  const {
    summary,
    graphs,
    selectedGraphId,
    graphDocument,
    graphValidation,
    pendingFocusTarget,
    graphKeyword,
    onKeywordChange,
    onSelectGraph,
    onFocusGraph,
    onSaveDocument,
    onAutoLayoutDocument,
    onLoadNodeCatalog,
    onReloadGraphDocument,
    onPublishGraph,
    busy,
    autoLayoutPending,
    publishJobs,
    onRevealPath,
    onSessionSnapshotChange,
    onSessionBridgeChange,
    gstsStatus,
    gstsProjects,
    selectedGstsSource,
    gstsSourceDetail,
    gstsSourceDetailPending,
    onSelectGstsSource,
    gstsArtifacts,
    selectedGstsArtifactId,
    gstsArtifactDetail,
    gstsArtifactDetailPending,
    onSelectGstsArtifact,
    gstsCompileJobs,
    gstsCompilePending,
    onCompileGstsProject,
    tools,
    onOpenTool,
  } = props;

  const activeGraphIdRef = useRef("");
  const [baselineDocument, setBaselineDocument] = useState<GraphDocument | null>(null);
  const [draftDocument, setDraftDocument] = useState<GraphDocument | null>(null);
  const [documentMtime, setDocumentMtime] = useState<number | null | undefined>(null);
  const [selection, setSelection] = useState<GraphSelectionState>(emptySelection());
  const [past, setPast] = useState<GraphDocument[]>([]);
  const [future, setFuture] = useState<GraphDocument[]>([]);
  const [saveState, setSaveState] = useState<GraphSaveState>("clean");
  const [errorMessage, setErrorMessage] = useState("");
  const [nodeCatalog, setNodeCatalog] = useState<GraphNodeCatalogPayload | null>(null);
  const [nodeCatalogOpen, setNodeCatalogOpen] = useState(false);
  const [nodeCatalogBusy, setNodeCatalogBusy] = useState(false);
  const [nodeCatalogQuery, setNodeCatalogQuery] = useState("");
  const [insertContext, setInsertContext] = useState<GraphNodeInsertContext | null>(null);

  const selectedGraph = graphs.find((graph) => graph.graph_id === selectedGraphId) ?? null;
  const hasUnsavedChanges = useMemo(
    () => !sameDocument(draftDocument, baselineDocument),
    [baselineDocument, draftDocument],
  );
  const focusedNode = useMemo(() => {
    if (!draftDocument) {
      return null;
    }
    const focusNodeId = selection.focus_node_id ?? selection.node_ids?.[0] ?? "";
    return draftDocument.nodes.find((node) => node.id === focusNodeId) ?? null;
  }, [draftDocument, selection]);
  const focusedEdge = useMemo(() => {
    if (!draftDocument) {
      return null;
    }
    const focusEdgeId = selection.focus_edge_id ?? selection.edge_ids?.[0] ?? "";
    return draftDocument.edges.find((edge) => edge.id === focusEdgeId) ?? null;
  }, [draftDocument, selection]);

  const currentViewport =
    pendingFocusTarget && pendingFocusTarget.graph_id === selectedGraphId
      ? pendingFocusTarget.viewport
      : graphDocument?.viewport ?? null;
  const issueCount = graphValidation?.issue_count ?? 0;
  const selectedNodeCount = selection.node_ids?.length ?? 0;
  const selectedEdgeCount = selection.edge_ids?.length ?? 0;
  const latestJob = publishJobs[0] ?? null;
  const reviewProjects = gstsProjects ?? [];
  const sourceEntries = reviewProjects.flatMap((project) =>
    project.entries.map((entry) => ({
      project,
      entry,
    })),
  );
  const selectedSource =
    sourceEntries.find(
      (item) =>
        item.project.project_id === selectedGstsSource?.projectId &&
        item.entry.source_id === selectedGstsSource?.sourceId,
    ) ??
    sourceEntries[0] ??
    null;
  const activeSourceDetail =
    gstsSourceDetail?.project.project_id === selectedSource?.project.project_id &&
    gstsSourceDetail?.source.source_id === selectedSource?.entry.source_id
      ? gstsSourceDetail
      : null;
  const sourceSummaryEntries = Object.entries(activeSourceDetail?.detail.summary ?? {})
    .filter(([, value]) => value !== "" && value !== undefined && value !== null)
    .slice(0, 8);
  const reviewArtifacts = gstsArtifacts ?? [];
  const selectedArtifact =
    reviewArtifacts.find((artifact) => artifact.artifact_id === selectedGstsArtifactId) ??
    reviewArtifacts[0] ??
    null;
  const activeArtifactDetail =
    gstsArtifactDetail?.artifact.artifact_id === selectedArtifact?.artifact_id ? gstsArtifactDetail : null;
  const artifactSummaryEntries = Object.entries(activeArtifactDetail?.detail.summary ?? {})
    .filter(([, value]) => value !== "" && value !== undefined && value !== null)
    .slice(0, 8);
  const compileJobs = gstsCompileJobs ?? [];
  const latestCompileJob = compileJobs[0] ?? null;
  const compileJobByProject = new Map<string, GstsCompileJob>();
  for (const job of compileJobs) {
    if (!compileJobByProject.has(job.project_id)) {
      compileJobByProject.set(job.project_id, job);
    }
  }
  const reviewTools = (tools ?? [])
    .filter((tool) => REVIEW_TOOL_IDS.has(tool.tool_id))
    .sort((left, right) => (left.sort_order ?? 0) - (right.sort_order ?? 0));
  const bridgeReady = Boolean(
    gstsStatus?.bridge.script_exists &&
      gstsStatus.bridge.package_json_exists &&
      gstsStatus.bridge.genshin_ts_version,
  );

  const filteredCatalogItems = useMemo(() => {
    const items = nodeCatalog?.items ?? [];
    const keyword = nodeCatalogQuery.trim().toLowerCase();
    if (!keyword) {
      return items;
    }
    return items.filter((item) =>
      item.search_fields.join(" ").toLowerCase().includes(keyword),
    );
  }, [nodeCatalog, nodeCatalogQuery]);

  useEffect(() => {
    if (!graphDocument) {
      activeGraphIdRef.current = "";
      setBaselineDocument(null);
      setDraftDocument(null);
      setDocumentMtime(null);
      setSelection(emptySelection());
      setPast([]);
      setFuture([]);
      setSaveState("clean");
      setErrorMessage("");
      setNodeCatalog(null);
      setNodeCatalogOpen(false);
      return;
    }

    const incomingDocument = cloneDocument(graphDocument.document);
    const sameGraph = activeGraphIdRef.current === graphDocument.graph_id;
    activeGraphIdRef.current = graphDocument.graph_id;

    if (!sameGraph || (saveState !== "conflict" && saveState !== "reloading")) {
      setBaselineDocument(incomingDocument);
      setDraftDocument(incomingDocument);
      setDocumentMtime(graphDocument.document_mtime ?? null);
      setSelection(graphDocument.selection ?? emptySelection());
      setPast([]);
      setFuture([]);
      setSaveState("clean");
      setErrorMessage("");
      if (nodeCatalog?.graph_id !== graphDocument.graph_id) {
        setNodeCatalog(null);
        setNodeCatalogOpen(false);
      }
      return;
    }

    setBaselineDocument(incomingDocument);
    setDocumentMtime(graphDocument.document_mtime ?? null);
    if (saveState === "reloading") {
      const keepDirty = !sameDocument(draftDocument, incomingDocument);
      setSaveState(keepDirty ? "dirty" : "clean");
      setErrorMessage(
        keepDirty
          ? "已重新加载最新服务端副本。请检查草稿，然后重试保存或丢弃本地修改。"
          : "",
      );
    }
  }, [graphDocument, nodeCatalog?.graph_id]);

  useEffect(() => {
    if (!pendingFocusTarget || pendingFocusTarget.graph_id !== selectedGraphId) {
      return;
    }
    setSelection(pendingFocusTarget.selection);
  }, [pendingFocusTarget, selectedGraphId]);

  useEffect(() => {
    if (saveState === "saving" || saveState === "conflict" || saveState === "reloading") {
      return;
    }
    setSaveState(hasUnsavedChanges ? "dirty" : "clean");
  }, [hasUnsavedChanges, saveState]);

  function commitDocumentUpdate(updater: (current: GraphDocument) => GraphDocument) {
    if (!draftDocument) {
      return;
    }
    const previous = cloneDocument(draftDocument);
    const next = updater(cloneDocument(draftDocument));
    if (sameDocument(previous, next)) {
      return;
    }
    setPast((current) => [...current.slice(-39), previous]);
    setFuture([]);
    setDraftDocument(next);
    setSaveState("dirty");
    setErrorMessage("");
  }

  function replaceDocumentWithoutHistory(nextDocument: GraphDocument) {
    setDraftDocument(cloneDocument(nextDocument));
  }

  function pushHistorySnapshot(previousDocument: GraphDocument) {
    setPast((current) => [...current.slice(-39), cloneDocument(previousDocument)]);
    setFuture([]);
    setSaveState("dirty");
  }

  function handleUndo() {
    if (!draftDocument || past.length === 0) {
      return;
    }
    const previous = past[past.length - 1];
    setPast((current) => current.slice(0, -1));
    setFuture((current) => [cloneDocument(draftDocument), ...current].slice(0, 40));
    setDraftDocument(cloneDocument(previous));
    setSaveState("dirty");
  }

  function handleRedo() {
    if (!draftDocument || future.length === 0) {
      return;
    }
    const [next, ...rest] = future;
    setFuture(rest);
    setPast((current) => [...current.slice(-39), cloneDocument(draftDocument)]);
    setDraftDocument(cloneDocument(next));
    setSaveState("dirty");
  }

  function handleDeleteSelection() {
    if (!draftDocument || ((selection.node_ids?.length ?? 0) === 0 && (selection.edge_ids?.length ?? 0) === 0)) {
      return;
    }
    const selectedNodeIdSet = new Set(selection.node_ids ?? []);
    const selectedEdgeIdSet = new Set(selection.edge_ids ?? []);
    commitDocumentUpdate((current) => {
      current.nodes = current.nodes.filter((node) => !selectedNodeIdSet.has(node.id));
      current.edges = current.edges.filter(
        (edge) =>
          !selectedEdgeIdSet.has(edge.id) &&
          !selectedNodeIdSet.has(edge.src_node) &&
          !selectedNodeIdSet.has(edge.dst_node),
      );
      return current;
    });
    setSelection(emptySelection());
  }

  function handleDuplicateSelection() {
    if (!draftDocument || (selection.node_ids?.length ?? 0) === 0) {
      return;
    }
    const duplicatedIds: string[] = [];
    const selectedNodeIdSet = new Set(selection.node_ids ?? []);
    commitDocumentUpdate((current) => {
      const originals = current.nodes
        .filter((node) => selectedNodeIdSet.has(node.id))
        .map((node) => cloneDocument(node));
      for (const original of originals) {
        const duplicated = cloneDocument(original);
        duplicated.id = nextEntityId(current, "node");
        duplicated.pos = [
          Number(duplicated.pos?.[0] ?? 0) + 56,
          Number(duplicated.pos?.[1] ?? 0) + 56,
        ];
        duplicatedIds.push(duplicated.id);
        current.nodes.push(duplicated);
      }
      return current;
    });
    setSelection({
      node_ids: duplicatedIds,
      edge_ids: [],
      focus_node_id: duplicatedIds[0] ?? "",
      focus_edge_id: "",
    });
  }

  async function handleSave() {
    if (!draftDocument || !selectedGraphId || !hasUnsavedChanges) {
      return;
    }
    try {
      setSaveState("saving");
      setErrorMessage("");
      const response = await onSaveDocument(draftDocument, documentMtime);
      const savedDocument = cloneDocument(response.document);
      setBaselineDocument(savedDocument);
      setDraftDocument(savedDocument);
      setDocumentMtime(response.document_mtime ?? null);
      setPast([]);
      setFuture([]);
      setSaveState("clean");
    } catch (error) {
      const message =
        error instanceof Error ? error.message : "保存当前蓝图草稿失败。";
      const isConflict = message.toLowerCase().includes("changed on disk");
      setSaveState(isConflict ? "conflict" : "save_error");
      setErrorMessage(
        isConflict
          ? "服务端副本已在磁盘上变更。请重新加载最新文档、丢弃草稿，或重新加载后再重试保存。"
          : message,
      );
    }
  }

  async function handleAutoLayout() {
    if (!draftDocument || !selectedGraphId) {
      return;
    }
    try {
      setErrorMessage("");
      const before = cloneDocument(draftDocument);
      const response = await onAutoLayoutDocument(draftDocument);
      setPast((current) => [...current.slice(-39), before]);
      setFuture([]);
      setDraftDocument(cloneDocument(response.document));
      setSelection(response.selection ?? selection);
      setSaveState("dirty");
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "当前蓝图自动布局失败。",
      );
    }
  }

  async function loadNodeCatalog(context: GraphNodeInsertContext) {
    if (!selectedGraphId) {
      return;
    }
    setInsertContext(context);
    setNodeCatalogOpen(true);
    setNodeCatalogQuery("");
    if (nodeCatalog?.graph_id === selectedGraphId) {
      return;
    }
    try {
      setNodeCatalogBusy(true);
      setErrorMessage("");
      const payload = await onLoadNodeCatalog(selectedGraphId);
      setNodeCatalog(payload);
    } catch (error) {
      setErrorMessage(
        error instanceof Error ? error.message : "加载此蓝图的节点目录失败。",
      );
    } finally {
      setNodeCatalogBusy(false);
    }
  }

  function insertNodeFromCatalog(item: GraphNodeCatalogItem) {
    if (!draftDocument) {
      return;
    }
    const newNode = buildNodeFromCatalogItem(item, draftDocument, selection, insertContext);
    const built = buildAutoConnectedDocument(draftDocument, newNode, item, insertContext);
    commitDocumentUpdate(() => built.document);
    setSelection({
      node_ids: [newNode.id],
      edge_ids: built.createdEdgeId ? [built.createdEdgeId] : [],
      focus_node_id: newNode.id,
      focus_edge_id: "",
    });
    setNodeCatalogOpen(false);
    setInsertContext(null);
  }

  async function reloadServerCopy() {
    if (!selectedGraphId) {
      return;
    }
    setSaveState("reloading");
    setErrorMessage("");
    await onReloadGraphDocument(selectedGraphId);
  }

  function discardLocalDraft() {
    if (!baselineDocument) {
      return;
    }
    setDraftDocument(cloneDocument(baselineDocument));
    setPast([]);
    setFuture([]);
    setSelection(graphDocument?.selection ?? emptySelection());
    setSaveState("clean");
    setErrorMessage("");
  }

  useEffect(() => {
    onSessionSnapshotChange({
      graphId: selectedGraphId,
      graphName: graphDocument?.name ?? selectedGraph?.name ?? selectedGraphId,
      draftDocument,
      documentMtime,
      selection,
      focusedNode,
      focusedEdge,
      saveState,
      issueCount: graphValidation?.issue_count ?? 0,
      validationIssues: graphValidation?.issue_details ?? [],
      hasUnsavedChanges,
      errorMessage,
      nodeCatalog,
    });
  }, [
    documentMtime,
    draftDocument,
    errorMessage,
    focusedEdge,
    focusedNode,
    graphDocument?.name,
    graphValidation?.issue_count,
    graphValidation?.issue_details,
    hasUnsavedChanges,
    nodeCatalog,
    onSessionSnapshotChange,
    saveState,
    selectedGraph?.name,
    selectedGraphId,
    selection,
  ]);

  useEffect(() => {
    const bridge: GraphEditorSessionBridge = {
      updateNodeField: (field, value) => {
        if (!focusedNode) {
          return;
        }
        commitDocumentUpdate((current) => {
          const node = current.nodes.find((item) => item.id === focusedNode.id);
          if (!node) {
            return current;
          }
          node[field] = value;
          return current;
        });
      },
      updateNodeInputConstant: (portName, value) => {
        if (!focusedNode) {
          return;
        }
        commitDocumentUpdate((current) => {
          const node = current.nodes.find((item) => item.id === focusedNode.id);
          if (!node) {
            return current;
          }
          node.input_constants = {
            ...(node.input_constants ?? {}),
            [portName]: parseConstantValue(value),
          };
          return current;
        });
      },
      reloadServerCopy,
      discardLocalDraft,
      retrySaveAfterReload: handleSave,
    };
    onSessionBridgeChange(bridge);
    return () => onSessionBridgeChange(null);
  }, [focusedNode, onSessionBridgeChange]);

  return (
    <div className="workspace-stack" data-testid="workspace-page">
      <section className="workspace-hero graph-review-hero" data-testid="graph-review-studio">
        <div className="workspace-hero__copy">
          <div className="panel__eyebrow">Graph Review Studio / genshin-ts</div>
          <h2>TypeScript is the logic source</h2>
          <p>
            Ayaya now works as the review overlay: graph layout, comments, validation, preview, collage, and publish
            checks stay here while genshin-ts TypeScript remains the editable source for game logic.
          </p>
        </div>
        <div className="workspace-hero__selected">
          <span>Review contract</span>
          <strong>{gstsStatus?.strategy.review_mode ?? "overlay_only_v1"}</strong>
          <small>{gstsStatus?.strategy.writeback ?? "disabled_v1"}</small>
        </div>
      </section>

      <section className="workspace-command-strip graph-review-strip" data-testid="graph-review-strip">
        <div className={`workspace-command-strip__item ${reviewProjects.length > 0 ? "is-clean" : "is-warning"}`}>
          <span>TS projects</span>
          <strong>{reviewProjects.length}</strong>
        </div>
        <div className={`workspace-command-strip__item ${reviewArtifacts.length > 0 ? "is-clean" : ""}`}>
          <span>Artifacts</span>
          <strong>{reviewArtifacts.length}</strong>
        </div>
        <div className={`workspace-command-strip__item ${bridgeReady ? "is-clean" : "is-warning"}`}>
          <span>Bridge</span>
          <strong>{bridgeReady ? `genshin-ts ${gstsStatus?.bridge.genshin_ts_version}` : "needs setup"}</strong>
        </div>
        <div className={`workspace-command-strip__item ${compileStripClass(latestCompileJob?.status)}`}>
          <span>Compile</span>
          <strong>
            {latestCompileJob
              ? `${latestCompileJob.project_name} / ${latestCompileJob.status}`
              : "idle --noinject"}
          </strong>
        </div>
        <div className="workspace-command-strip__item is-clean">
          <span>Graph overlay</span>
          <strong>{draftDocument?.nodes.length ?? graphDocument?.document.nodes.length ?? 0} nodes visible</strong>
        </div>
      </section>

      <section className="workspace-panel-grid graph-review-grid" data-testid="graph-review-grid">
        <article className="panel graph-review-panel">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">TypeScript project intake</div>
              <h2>genshin-ts sources</h2>
              <p>
                The scanner looks for gsts config files and skips heavy folders such as node_modules, build caches,
                and VCS directories.
              </p>
            </div>
            <div className="panel__badge">{reviewProjects.length} projects</div>
          </div>
          <div className="graph-review-list">
            {reviewProjects.slice(0, 5).map((project) => {
              const compileJob = compileJobByProject.get(project.project_id);
              const compileActive = compileJob ? isCompileActive(compileJob.status) : false;
              return (
                <div key={project.project_id} className="graph-review-project-group">
                  <div className="graph-review-row graph-review-row--project">
                    <button
                      type="button"
                      className="graph-review-row__main"
                      onClick={() => onRevealPath(project.root_path)}
                    >
                      <span>
                        <strong>{project.name}</strong>
                        <em>{compactPath(project.config_relative_path)}</em>
                      </span>
                      <b>{project.entry_count} entries</b>
                    </button>
                    <div className="graph-review-row__side">
                      {compileJob ? (
                        <span
                          className={`graph-review-status graph-review-status--${compileStatusTone(
                            compileJob.status,
                          )}`}
                        >
                          {compileJob.status}
                        </span>
                      ) : null}
                      <button
                        type="button"
                        className="graph-review-compile-button"
                        aria-label={`Compile ${project.name}`}
                        disabled={!onCompileGstsProject || gstsCompilePending || compileActive}
                        onClick={() => onCompileGstsProject?.(project.project_id)}
                      >
                        <span className="material-symbols-outlined" aria-hidden="true">
                          {compileActive ? "sync" : "play_arrow"}
                        </span>
                        <span>{compileActive ? "Running" : "Compile"}</span>
                      </button>
                    </div>
                  </div>
                  {project.entries.slice(0, 3).map((entry: GstsSourceEntry) => (
                    <div
                      key={`${project.project_id}:${entry.source_id}`}
                      className={`graph-review-row graph-review-row--source ${
                        selectedSource?.project.project_id === project.project_id &&
                        selectedSource.entry.source_id === entry.source_id
                          ? "is-selected"
                          : ""
                      }`}
                    >
                      <button
                        type="button"
                        className="graph-review-row__main"
                        onClick={() =>
                          onSelectGstsSource?.({
                            projectId: project.project_id,
                            sourceId: entry.source_id,
                          })
                        }
                      >
                        <span>
                          <strong>{compactPath(entry.source_id)}</strong>
                          <em>{compactPath(entry.relative_path)}</em>
                        </span>
                        <b>{Math.max(1, Math.round((entry.size_bytes ?? 0) / 1024))} KB</b>
                      </button>
                      <button
                        type="button"
                        className="graph-review-reveal-button"
                        aria-label={`Reveal ${entry.relative_path}`}
                        onClick={() => onRevealPath(entry.path)}
                      >
                        <span className="material-symbols-outlined" aria-hidden="true">
                          folder_open
                        </span>
                      </button>
                    </div>
                  ))}
                  {project.entries.length > 3 ? (
                    <div className="graph-review-row graph-review-row--note">
                      <span>
                        <strong>{project.entries.length - 3} more source entries</strong>
                        <em>Shown entries are capped to keep this review lane scannable.</em>
                      </span>
                    </div>
                    ) : null}
                </div>
              );
            })}
            {reviewProjects.length === 0 ? (
              <div className="empty-state empty-state--accent">
                No gsts.config.ts project has been found yet. Add a genshin-ts project next to this workspace or inside
                the Ayaya tree, then the review surface will bind it automatically.
              </div>
            ) : null}
          </div>
        </article>

        <article className="panel graph-review-panel">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">Review artifacts</div>
              <h2>compiled outputs</h2>
              <p>
                IR JSON, .gs.ts, and .gia outputs become inspectable evidence before publish or inject actions proceed.
              </p>
            </div>
            <div className="panel__badge">{reviewArtifacts.length} files</div>
          </div>
          <div className="graph-review-list">
            {reviewArtifacts.slice(0, 6).map((artifact) => (
              <div
                key={artifact.artifact_id}
                className={`graph-review-row graph-review-row--artifact ${
                  artifact.artifact_id === selectedArtifact?.artifact_id ? "is-selected" : ""
                }`}
              >
                <button
                  type="button"
                  className="graph-review-row__main"
                  onClick={() => onSelectGstsArtifact?.(artifact.artifact_id)}
                >
                  <span>
                    <strong>{artifactTypeLabel(artifact.type)}</strong>
                    <em>{compactPath(artifact.relative_path)}</em>
                  </span>
                  <b>{Math.max(1, Math.round(artifact.size_bytes / 1024))} KB</b>
                </button>
                <button
                  type="button"
                  className="graph-review-reveal-button"
                  aria-label={`Reveal ${artifact.relative_path}`}
                  onClick={() => onRevealPath(artifact.path)}
                >
                  <span className="material-symbols-outlined" aria-hidden="true">
                    folder_open
                  </span>
                </button>
              </div>
            ))}
            {reviewArtifacts.length === 0 ? (
              <div className="empty-state empty-state--accent">
                No compiled artifacts are available yet. The legacy graph publish lane below remains usable while the
                TypeScript-first compile path is introduced.
              </div>
            ) : null}
          </div>
        </article>
      </section>

      <section className="panel graph-review-source-detail" data-testid="graph-review-source-detail">
        <div className="panel__header">
          <div>
            <div className="panel__eyebrow">Source review</div>
            <h2>{selectedSource ? compactPath(selectedSource.entry.source_id) : "TypeScript source"}</h2>
            <p>Review reads discovered TypeScript entries only, with bounded previews and gsts usage signals.</p>
          </div>
          <div className="panel__badge">{selectedSource?.project.name ?? "idle"}</div>
        </div>
        {selectedSource ? (
          <div className="graph-review-source-detail__body">
            <div className="graph-review-source-detail__metrics">
              <div>
                <span>size</span>
                <strong>{Math.max(1, Math.round((selectedSource.entry.size_bytes ?? 0) / 1024))} KB</strong>
              </div>
              <div>
                <span>modified</span>
                <strong>{formatModifiedTime(selectedSource.entry.modified_time ?? 0)}</strong>
              </div>
              <div>
                <span>project</span>
                <strong>{selectedSource.project.name}</strong>
              </div>
              <div>
                <span>preview</span>
                <strong>
                  {gstsSourceDetailPending
                    ? "loading"
                    : activeSourceDetail?.detail.truncated
                      ? "truncated"
                      : "bounded"}
                </strong>
              </div>
            </div>
            <div className="graph-review-source-detail__summary">
              {sourceSummaryEntries.length > 0 ? (
                sourceSummaryEntries.map(([key, value]) => (
                  <div key={key}>
                    <span>{key}</span>
                    <strong>{formatArtifactSummaryValue(value)}</strong>
                  </div>
                ))
              ) : (
                <div>
                  <span>status</span>
                  <strong>{gstsSourceDetailPending ? "loading source detail" : "no summary available"}</strong>
                </div>
              )}
            </div>
            <pre className="graph-review-source-detail__preview">
              {activeSourceDetail?.detail.preview ||
                (gstsSourceDetailPending ? "Loading source preview..." : "No preview available.")}
            </pre>
          </div>
        ) : (
          <div className="empty-state empty-state--accent">
            Add TypeScript source entries to a discovered genshin-ts project to inspect source review details here.
          </div>
        )}
      </section>

      <section className="panel graph-review-artifact-detail" data-testid="graph-review-artifact-detail">
        <div className="panel__header">
          <div>
            <div className="panel__eyebrow">Artifact review</div>
            <h2>{selectedArtifact ? compactPath(selectedArtifact.relative_path) : "compiled evidence"}</h2>
            <p>Review reads discovered outputs only, with bounded previews for source, IR JSON, and .gia files.</p>
          </div>
          <div className="panel__badge">
            {selectedArtifact ? artifactTypeLabel(selectedArtifact.type) : "idle"}
          </div>
        </div>
        {selectedArtifact ? (
          <div className="graph-review-artifact-detail__body">
            <div className="graph-review-artifact-detail__metrics">
              <div>
                <span>size</span>
                <strong>{Math.max(1, Math.round(selectedArtifact.size_bytes / 1024))} KB</strong>
              </div>
              <div>
                <span>modified</span>
                <strong>{formatModifiedTime(selectedArtifact.modified_time)}</strong>
              </div>
              <div>
                <span>project</span>
                <strong>{activeArtifactDetail?.project?.name ?? selectedArtifact.project_id}</strong>
              </div>
              <div>
                <span>preview</span>
                <strong>
                  {gstsArtifactDetailPending
                    ? "loading"
                    : activeArtifactDetail?.detail.truncated
                      ? "truncated"
                      : "bounded"}
                </strong>
              </div>
            </div>
            <div className="graph-review-artifact-detail__summary">
              {artifactSummaryEntries.length > 0 ? (
                artifactSummaryEntries.map(([key, value]) => (
                  <div key={key}>
                    <span>{key}</span>
                    <strong>{formatArtifactSummaryValue(value)}</strong>
                  </div>
                ))
              ) : (
                <div>
                  <span>status</span>
                  <strong>{gstsArtifactDetailPending ? "loading artifact detail" : "no summary available"}</strong>
                </div>
              )}
            </div>
            <pre className="graph-review-artifact-detail__preview">
              {activeArtifactDetail?.detail.preview ||
                (gstsArtifactDetailPending ? "Loading artifact preview..." : "No preview available.")}
            </pre>
          </div>
        ) : (
          <div className="empty-state empty-state--accent">
            Select a compiled artifact after running a compile-only job to inspect bounded review details here.
          </div>
        )}
      </section>

      <section className="panel graph-review-compile" data-testid="graph-review-compile-jobs">
        <div className="panel__header">
          <div>
            <div className="panel__eyebrow">Safe TypeScript compile</div>
            <h2>compile-only job lane</h2>
            <p>Project compiles use local genshin-ts with --noinject, then refresh artifacts for review.</p>
          </div>
          <div
            className={`panel__badge graph-review-status graph-review-status--${compileStatusTone(
              latestCompileJob?.status,
            )}`}
          >
            {latestCompileJob?.status ?? "idle"}
          </div>
        </div>
        <div className="publish-console graph-review-compile__console">
          {latestCompileJob ? (
            <>
              <div className="publish-console__line">
                <span>project</span>
                <strong>
                  {latestCompileJob.project_name} / {latestCompileJob.status}
                </strong>
              </div>
              <div className="publish-console__line">
                <span>mode</span>
                <strong>
                  {latestCompileJob.mode} / {latestCompileJob.noinject ? "--noinject" : "inject enabled"}
                </strong>
              </div>
              <div className="publish-console__line">
                <span>out</span>
                <strong>
                  {compactPath(latestCompileJob.out_dir)} / {latestCompileJob.artifacts.length} artifacts
                </strong>
              </div>
              {latestCompileJob.logs.slice(-3).map((line, index) => (
                <div className="publish-console__line" key={`compile-log-${latestCompileJob.job_id}-${index}`}>
                  <span>log</span>
                  <strong>{line}</strong>
                </div>
              ))}
              {latestCompileJob.diagnostics.slice(-2).map((line, index) => (
                <div
                  className="publish-console__line publish-console__line--warning"
                  key={`compile-diagnostic-${latestCompileJob.job_id}-${index}`}
                >
                  <span>diag</span>
                  <strong>{line}</strong>
                </div>
              ))}
              {latestCompileJob.error ? (
                <div className="publish-console__line publish-console__line--warning">
                  <span>error</span>
                  <strong>{latestCompileJob.error}</strong>
                </div>
              ) : null}
            </>
          ) : (
            <div className="publish-console__line">
              <span>idle</span>
              <strong>No compile-only jobs have run yet.</strong>
            </div>
          )}
        </div>
        {compileJobs.length > 0 ? (
          <div className="graph-review-compile__jobs">
            {compileJobs.slice(0, 4).map((job) => (
              <div className="graph-review-compile__job" key={job.job_id}>
                <span>{job.project_name}</span>
                <strong>{job.status}</strong>
                <em>{job.noinject ? "--noinject" : "inject enabled"}</em>
              </div>
            ))}
          </div>
        ) : null}
      </section>

      <section className="panel graph-review-toolbelt" data-testid="graph-review-toolbelt">
        <div className="panel__header">
          <div>
            <div className="panel__eyebrow">Preview and review tools</div>
            <h2>existing creative surfaces stay attached</h2>
            <p>Preview, collage, UI Workbench, and effect preview remain first-class review actions beside the graph.</p>
          </div>
          <div className="panel__badge">{reviewTools.length} linked tools</div>
        </div>
        <div className="graph-review-toolbelt__grid">
          {reviewTools.map((tool) => (
            <button
              key={tool.tool_id}
              type="button"
              className="graph-review-tool"
              onClick={() => onOpenTool?.(tool)}
            >
              <span className="material-symbols-outlined" aria-hidden="true">
                {tool.tool_id === "ui_workbench" ? "design_services" : "web_asset"}
              </span>
              <strong>{reviewToolTitle(tool)}</strong>
              <em>{tool.available ? tool.surface ?? tool.kind : "planned"}</em>
            </button>
          ))}
        </div>
      </section>

      <section className="workspace-hero">
        <div className="workspace-hero__copy">
          <div className="panel__eyebrow">模式：蓝图编辑器</div>
          <h2>蓝图编辑器</h2>
          <p>
            在壳体内原生编辑图，同时由 Python 持有文档真源、校验和编译注入。
            索引、画布、检查器和发布队列都保留在同一张操作视图里。
          </p>
        </div>
        <div className="workspace-hero__selected">
          <span>当前焦点</span>
          <strong>{selectedGraphId || "未选择蓝图"}</strong>
        </div>
      </section>

      <section className="workspace-command-strip" data-testid="workspace-command-strip">
        <div className="workspace-command-strip__item">
          <span>节点</span>
          <strong>{draftDocument?.nodes.length ?? graphDocument?.document.nodes.length ?? 0}</strong>
        </div>
        <div className="workspace-command-strip__item">
          <span>边</span>
          <strong>{draftDocument?.edges.length ?? graphDocument?.document.edges.length ?? 0}</strong>
        </div>
        <div className={`workspace-command-strip__item ${issueCount > 0 ? "is-warning" : "is-clean"}`}>
          <span>校验</span>
          <strong>{issueCount ? `${issueCount} 个问题` : "干净"}</strong>
        </div>
        <div className="workspace-command-strip__item">
          <span>选择</span>
          <strong>{selectedNodeCount} 个节点 / {selectedEdgeCount} 条边</strong>
        </div>
        <div className="workspace-command-strip__item">
          <span>草稿</span>
          <strong>{saveStateLabel(saveState, hasUnsavedChanges)}</strong>
        </div>
      </section>

      <section className="panel workspace-stage">
        <div className="workspace-stage__header">
          <div>
            <div className="panel__eyebrow">壳体画布</div>
            <h2>{selectedGraph?.name || "蓝图画布等待选择"}</h2>
            <p>
              打开图、焦点跳转、添加节点、编辑常量、保存、校验和发布都留在同一条壳体原生路径上，
              持久化仍由 Python 服务负责。
            </p>
          </div>
          <div className="panel__badge">{selectedGraph?.graph_type || "无图"}</div>
        </div>

        <GraphWorkspaceCanvas
          graphId={selectedGraphId}
          graphName={graphDocument?.name ?? selectedGraph?.name ?? selectedGraphId}
          graphType={graphDocument?.graph_type ?? selectedGraph?.graph_type ?? "graph"}
          document={draftDocument}
          validation={graphValidation}
          selection={selection}
          viewport={currentViewport}
          pendingFocusTarget={pendingFocusTarget}
          saveState={saveState}
          errorMessage={errorMessage}
          hasUnsavedChanges={hasUnsavedChanges}
          canUndo={past.length > 0}
          canRedo={future.length > 0}
          autoLayoutPending={autoLayoutPending}
          nodeCatalogPending={nodeCatalogBusy}
          onSave={handleSave}
          onAutoLayout={handleAutoLayout}
          onPublish={() => onPublishGraph(selectedGraphId)}
          onUndo={handleUndo}
          onRedo={handleRedo}
          onDeleteSelection={handleDeleteSelection}
          onDuplicateSelection={handleDuplicateSelection}
          onSelectionChange={setSelection}
          onCommitDocumentUpdate={commitDocumentUpdate}
          onReplaceDocumentWithoutHistory={replaceDocumentWithoutHistory}
          onPushHistorySnapshot={pushHistorySnapshot}
          onRequestNodeCatalog={loadNodeCatalog}
          onCanvasError={setErrorMessage}
        />

        {nodeCatalogOpen ? (
          <div className="node-catalog" data-testid="node-catalog">
            <div className="node-catalog__header">
              <div>
                <div className="panel__eyebrow">节点目录</div>
                <h3>添加蓝图节点</h3>
                <p>
                  可按标题、分类、描述、作用域或规范键搜索。插入的节点会落到指定画布位置，
                  当插入上下文带有连线意图时会自动连接。
                </p>
              </div>
              <button
                type="button"
                className="btn btn--ghost"
                onClick={() => {
                  setNodeCatalogOpen(false);
                  setInsertContext(null);
                }}
              >
                关闭
              </button>
            </div>
            <div className="node-catalog__controls">
              <input
                className="search-input"
                value={nodeCatalogQuery}
                onChange={(event) => setNodeCatalogQuery(event.target.value)}
                placeholder="搜索节点、分类、作用域或规范 ID"
              />
            </div>
            <div className="node-catalog__list">
              {filteredCatalogItems.map((item) => (
                <button
                  key={item.node_type_id}
                  type="button"
                  className="node-catalog__item"
                  onClick={() => insertNodeFromCatalog(item)}
                >
                  <span className="node-catalog__item-title">{item.title}</span>
                  <span className="node-catalog__item-meta">
                    {item.category} / {item.node_def_ref.kind}
                  </span>
                  <span className="node-catalog__item-desc">
                    {item.description || "此节点暂无目录说明。"}
                  </span>
                </button>
              ))}
              {filteredCatalogItems.length === 0 ? (
                <div className="empty-state empty-state--accent">
                  没有节点匹配当前目录筛选。
                </div>
              ) : null}
            </div>
          </div>
        ) : null}

        <div className="workspace-stage__metrics">
          {Object.entries(summary).map(([key, value]) => (
            <div key={key} className="workspace-stage__metric">
              <span>{summaryLabel(key)}</span>
              <strong>{value}</strong>
            </div>
          ))}
        </div>
      </section>

      <section className="workspace-panel-grid workspace-panel-grid--editor">
        <article className="panel" data-testid="workspace-graph-list">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">蓝图索引</div>
              <h2>可用蓝图</h2>
              <p>
                选择、焦点跳转和编译注入都留在同一行里。现在的“打开”意味着壳体聚焦，
                而不是启动单独的 companion 进程。
              </p>
            </div>
            <input
              className="search-input"
              value={graphKeyword}
              onChange={(event) => onKeywordChange(event.target.value)}
              placeholder="搜索图 ID、标题、摘要或文件夹"
            />
          </div>
          <div className="graph-list">
            {graphs.map((graph) => (
              <GraphRow
                key={graph.graph_id}
                graph={graph}
                active={graph.graph_id === selectedGraphId}
                busy={busy}
                onSelect={() => onSelectGraph(graph.graph_id)}
                onOpen={() =>
                  onFocusGraph({
                    graph_id: graph.graph_id,
                    origin: "graph_list",
                  })
                }
                onPublish={() => onPublishGraph(graph.graph_id)}
              />
            ))}
            {graphs.length === 0 ? (
              <div className="empty-state">当前包范围内没有匹配的蓝图。</div>
            ) : null}
          </div>
        </article>

        <article className="panel" data-testid="workspace-publish-jobs">
          <div className="panel__header">
            <div>
              <div className="panel__eyebrow">发布队列</div>
              <h2>编译与注入任务</h2>
              <p>
                流水线状态、诊断、日志和产物定位都跟随壳体原生编辑会话。
              </p>
            </div>
            <div className="panel__badge">{publishJobs.length} 个任务</div>
          </div>
          <div className="publish-console" data-testid="publish-console">
            <div className="publish-console__line">
              <span>[队列]</span>
              <strong>{latestJob ? `${latestJob.graph_id} / ${latestJob.status}` : "没有活动任务"}</strong>
            </div>
            {(latestJob?.logs ?? []).slice(-3).map((line, index) => (
              <div key={`${line}-${index}`} className="publish-console__line">
                <span>[日志]</span>
                <strong>{line}</strong>
              </div>
            ))}
            {(latestJob?.diagnostics ?? []).slice(-2).map((line, index) => (
              <div key={`${line}-${index}`} className="publish-console__line publish-console__line--warning">
                <span>[诊断]</span>
                <strong>{line}</strong>
              </div>
            ))}
          </div>
          <div className="job-list">
            {publishJobs.map((job) => (
              <PublishJobCard key={job.job_id} job={job} onReveal={onRevealPath} />
            ))}
            {publishJobs.length === 0 ? (
              <div className="empty-state empty-state--accent">
                还没有创建发布任务。准备好后可从画布或图列表行启动编译与注入。
              </div>
            ) : null}
          </div>
        </article>
      </section>
    </div>
  );
}
