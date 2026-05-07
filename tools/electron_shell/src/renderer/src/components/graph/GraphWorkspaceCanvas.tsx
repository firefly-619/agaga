import { useDeferredValue, useEffect, useMemo, useState } from "react";
import {
  Background,
  BackgroundVariant,
  ConnectionMode,
  Controls,
  MarkerType,
  MiniMap,
  ReactFlow,
  type Connection,
  type Edge,
  type EdgeChange,
  type NodeChange,
  type OnConnectStartParams,
  type OnSelectionChangeParams,
  type ReactFlowInstance,
} from "@xyflow/react";

import type {
  GraphDocument,
  GraphDocumentEdge,
  GraphSelectionState,
  GraphViewportState,
  ValidationPayload,
} from "../../lib/api";
import type {
  GraphNodeInsertContext,
  GraphSaveState,
  PendingGraphFocusTarget,
} from "./graphEditorSession";
import {
  GraphCanvasNode,
  type GraphCanvasFlowNode,
  type GraphCanvasNodeData,
} from "./GraphCanvasNode";

type GraphCanvasEdgeData = {
  serialized: GraphDocumentEdge;
  isFocused: boolean;
};

type GraphCanvasProps = {
  graphId: string;
  graphName: string;
  graphType: string;
  document: GraphDocument | null;
  validation?: ValidationPayload;
  selection: GraphSelectionState;
  viewport: GraphViewportState | null;
  pendingFocusTarget: PendingGraphFocusTarget | null;
  saveState: GraphSaveState;
  errorMessage: string;
  hasUnsavedChanges: boolean;
  canUndo: boolean;
  canRedo: boolean;
  autoLayoutPending: boolean;
  nodeCatalogPending: boolean;
  onSave: () => void;
  onAutoLayout: () => void;
  onPublish: () => void;
  onUndo: () => void;
  onRedo: () => void;
  onDeleteSelection: () => void;
  onDuplicateSelection: () => void;
  onSelectionChange: (selection: GraphSelectionState) => void;
  onCommitDocumentUpdate: (updater: (current: GraphDocument) => GraphDocument) => void;
  onReplaceDocumentWithoutHistory: (document: GraphDocument) => void;
  onPushHistorySnapshot: (document: GraphDocument) => void;
  onRequestNodeCatalog: (context: GraphNodeInsertContext) => void;
  onCanvasError: (message: string) => void;
};

type CanvasNode = GraphCanvasFlowNode;
type CanvasEdge = Edge<GraphCanvasEdgeData>;

type PendingConnectionContext = {
  nodeId: string;
  portName: string;
  kind: "source" | "target";
};

const NODE_TYPES = {
  graphNode: GraphCanvasNode,
};

function saveStateText(saveState: GraphSaveState): string {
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

export function cloneDocument<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

function toCanvasNodes(document: GraphDocument, selection: GraphSelectionState): CanvasNode[] {
  const selectedNodeIds = new Set(selection.node_ids ?? []);
  const focusedNodeId = selection.focus_node_id ?? "";
  return document.nodes.map((node) => ({
    id: node.id,
    type: "graphNode",
    position: {
      x: Number(node.pos?.[0] ?? 0),
      y: Number(node.pos?.[1] ?? 0),
    },
    selected: selectedNodeIds.has(node.id),
    data: {
      serialized: cloneDocument(node),
      title: node.title,
      category: node.category,
      inputs: [...(node.inputs ?? [])],
      outputs: [...(node.outputs ?? [])],
      inputTypes: { ...(node.effective_input_types ?? {}) },
      outputTypes: { ...(node.effective_output_types ?? {}) },
      inputConstants: { ...(node.input_constants ?? {}) },
      isFocused: focusedNodeId === node.id,
    },
  }));
}

function toCanvasEdges(document: GraphDocument, selection: GraphSelectionState): CanvasEdge[] {
  const selectedEdgeIds = new Set(selection.edge_ids ?? []);
  const focusedEdgeId = selection.focus_edge_id ?? "";
  return document.edges.map((edge) => ({
    id: edge.id,
    source: edge.src_node,
    sourceHandle: edge.src_port,
    target: edge.dst_node,
    targetHandle: edge.dst_port,
    type: "smoothstep",
    selected: selectedEdgeIds.has(edge.id),
    markerEnd: {
      type: MarkerType.ArrowClosed,
    },
    data: {
      serialized: cloneDocument(edge),
      isFocused: focusedEdgeId === edge.id,
    },
    label: `${edge.src_port} -> ${edge.dst_port}`,
    className: `graph-flow__edge ${focusedEdgeId === edge.id ? "graph-flow__edge--focused" : ""}`.trim(),
  }));
}

export function nextEntityId(document: GraphDocument, prefix: "node" | "edge"): string {
  const ids = [
    ...document.nodes.map((node) => node.id),
    ...document.edges.map((edge) => edge.id),
  ];
  let maxIndex = 0;
  const matcher = new RegExp(`^${prefix}_(\\d+)$`);
  for (const id of ids) {
    const match = id.match(matcher);
    if (!match) {
      continue;
    }
    maxIndex = Math.max(maxIndex, Number(match[1] ?? 0));
  }
  return `${prefix}_${maxIndex + 1}`;
}

export function appendConnection(document: GraphDocument, connection: Connection): GraphDocument {
  const sourceHandle = String(connection.sourceHandle ?? "");
  const targetHandle = String(connection.targetHandle ?? "");
  if (!connection.source || !connection.target || !sourceHandle || !targetHandle) {
    return document;
  }
  const exists = document.edges.some(
    (edge) =>
      edge.src_node === connection.source &&
      edge.src_port === sourceHandle &&
      edge.dst_node === connection.target &&
      edge.dst_port === targetHandle,
  );
  if (exists) {
    return document;
  }
  document.edges.push({
    id: nextEntityId(document, "edge"),
    src_node: connection.source,
    src_port: sourceHandle,
    dst_node: connection.target,
    dst_port: targetHandle,
  });
  return document;
}

function pointerPosition(event: MouseEvent | TouchEvent) {
  if ("touches" in event && event.touches.length > 0) {
    return {
      x: event.touches[0].clientX,
      y: event.touches[0].clientY,
    };
  }
  if ("changedTouches" in event && event.changedTouches.length > 0) {
    return {
      x: event.changedTouches[0].clientX,
      y: event.changedTouches[0].clientY,
    };
  }
  return {
    x: (event as MouseEvent).clientX,
    y: (event as MouseEvent).clientY,
  };
}

export function GraphWorkspaceCanvas(props: GraphCanvasProps) {
  const {
    graphId,
    graphName,
    graphType,
    document,
    validation,
    selection,
    viewport,
    pendingFocusTarget,
    saveState,
    errorMessage,
    hasUnsavedChanges,
    canUndo,
    canRedo,
    autoLayoutPending,
    nodeCatalogPending,
    onSave,
    onAutoLayout,
    onPublish,
    onUndo,
    onRedo,
    onDeleteSelection,
    onDuplicateSelection,
    onSelectionChange,
    onCommitDocumentUpdate,
    onReplaceDocumentWithoutHistory,
    onPushHistorySnapshot,
    onRequestNodeCatalog,
    onCanvasError,
  } = props;

  const [flowInstance, setFlowInstance] = useState<ReactFlowInstance<CanvasNode, CanvasEdge> | null>(
    null,
  );
  const [dragSnapshot, setDragSnapshot] = useState<GraphDocument | null>(null);
  const [pendingConnection, setPendingConnection] = useState<PendingConnectionContext | null>(null);

  const flowNodes = useMemo(() => (document ? toCanvasNodes(document, selection) : []), [document, selection]);
  const flowEdges = useMemo(() => (document ? toCanvasEdges(document, selection) : []), [document, selection]);
  const deferredNodes = useDeferredValue(flowNodes);
  const deferredEdges = useDeferredValue(flowEdges);

  useEffect(() => {
    if (!flowInstance || !viewport) {
      return;
    }
    const handle = window.requestAnimationFrame(() => {
      void flowInstance.setViewport(viewport, { duration: 220 });
    });
    return () => window.cancelAnimationFrame(handle);
  }, [flowInstance, graphId, viewport?.x, viewport?.y, viewport?.zoom, pendingFocusTarget?.revision]);

  function handleNodesChange(changes: NodeChange<CanvasNode>[]) {
    if (!document || changes.length === 0) {
      return;
    }
    const removedIds = new Set(changes.filter((change) => change.type === "remove").map((change) => change.id));
    if (removedIds.size > 0) {
      onCommitDocumentUpdate((current) => {
        current.nodes = current.nodes.filter((node) => !removedIds.has(node.id));
        current.edges = current.edges.filter(
          (edge) => !removedIds.has(edge.src_node) && !removedIds.has(edge.dst_node),
        );
        return current;
      });
      onSelectionChange({
        node_ids: [],
        edge_ids: [],
        focus_node_id: "",
        focus_edge_id: "",
      });
      return;
    }

    const nextDocument = cloneDocument(document);
    let changed = false;
    for (const change of changes) {
      if (change.type !== "position" || !change.position) {
        continue;
      }
      const targetNode = nextDocument.nodes.find((node) => node.id === change.id);
      if (!targetNode) {
        continue;
      }
      targetNode.pos = [Number(change.position.x ?? 0), Number(change.position.y ?? 0)];
      changed = true;
    }
    if (changed) {
      onReplaceDocumentWithoutHistory(nextDocument);
    }
  }

  function handleEdgesChange(changes: EdgeChange<CanvasEdge>[]) {
    if (!document || changes.length === 0) {
      return;
    }
    const removedIds = new Set(changes.filter((change) => change.type === "remove").map((change) => change.id));
    if (removedIds.size === 0) {
      return;
    }
    onCommitDocumentUpdate((current) => {
      current.edges = current.edges.filter((edge) => !removedIds.has(edge.id));
      return current;
    });
    onSelectionChange({
      node_ids: [...(selection.node_ids ?? [])],
      edge_ids: (selection.edge_ids ?? []).filter((edgeId) => !removedIds.has(edgeId)),
      focus_node_id: selection.focus_node_id ?? "",
      focus_edge_id:
        removedIds.has(selection.focus_edge_id ?? "") ? "" : selection.focus_edge_id ?? "",
    });
  }

  function handleSelectionChange(params: OnSelectionChangeParams<CanvasNode, CanvasEdge>) {
    const nodeIds = params.nodes.map((node) => node.id);
    const edgeIds = params.edges.map((edge) => edge.id);
    onSelectionChange({
      node_ids: nodeIds,
      edge_ids: edgeIds,
      focus_node_id: edgeIds.length === 0 && nodeIds.length === 1 ? nodeIds[0] : "",
      focus_edge_id: edgeIds.length === 1 ? edgeIds[0] : "",
    });
  }

  if (!document) {
    return (
      <div className="empty-state empty-state--accent" data-testid="graph-canvas-empty">
        从索引中选择一个蓝图以加载网页工作区画布。
      </div>
    );
  }

  return (
    <section className="workspace-editor" data-testid="graph-workspace-canvas">
      <div className="workspace-editor__toolbar">
        <div className="workspace-editor__toolbar-copy">
          <div className="panel__eyebrow">画布工作区</div>
          <h3>{graphName}</h3>
          <p>
            蓝图编辑、焦点跳转、校验检查和发布现在都留在网页工作台内。
            双击面板或把连线拖到空白处即可插入节点。
          </p>
        </div>
        <div className="workspace-editor__toolbar-actions">
          <button
            type="button"
            className="btn btn--ghost"
            onClick={() => onRequestNodeCatalog({ origin: "toolbar" })}
            disabled={nodeCatalogPending}
          >
            {nodeCatalogPending ? "正在加载节点..." : "添加节点"}
          </button>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={onUndo}
            disabled={!canUndo || saveState === "saving" || autoLayoutPending}
          >
            撤销
          </button>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={onRedo}
            disabled={!canRedo || saveState === "saving" || autoLayoutPending}
          >
            重做
          </button>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={onDuplicateSelection}
            disabled={(selection.node_ids?.length ?? 0) === 0 || saveState === "saving" || autoLayoutPending}
          >
            复制节点
          </button>
          <button
            type="button"
            className="btn btn--ghost"
            onClick={onDeleteSelection}
            disabled={
              ((selection.node_ids?.length ?? 0) === 0 && (selection.edge_ids?.length ?? 0) === 0) ||
              saveState === "saving" ||
              autoLayoutPending
            }
          >
            删除选择
          </button>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={onAutoLayout}
            disabled={autoLayoutPending || saveState === "saving"}
          >
            {autoLayoutPending ? "正在布局..." : "自动布局"}
          </button>
          <button
            type="button"
            className="btn btn--secondary"
            onClick={onPublish}
            disabled={saveState === "saving" || autoLayoutPending}
          >
            编译并注入
          </button>
          <button
            type="button"
            className="btn btn--primary"
            onClick={onSave}
            disabled={!hasUnsavedChanges || saveState === "saving" || autoLayoutPending}
          >
            {saveState === "saving" ? "保存中..." : hasUnsavedChanges ? "保存蓝图" : "已保存"}
          </button>
        </div>
      </div>

      <div className="workspace-editor__status-strip">
        <div className="workspace-editor__status-card">
          <span>图类型</span>
          <strong>{graphType}</strong>
        </div>
        <div className="workspace-editor__status-card">
          <span>节点</span>
          <strong>{document.nodes.length}</strong>
        </div>
        <div className="workspace-editor__status-card">
          <span>边</span>
          <strong>{document.edges.length}</strong>
        </div>
        <div className="workspace-editor__status-card">
          <span>校验</span>
          <strong>{validation?.issue_count ?? 0} 个问题</strong>
        </div>
        <div className="workspace-editor__status-card">
          <span>草稿状态</span>
          <strong>{hasUnsavedChanges ? saveStateText(saveState) : "干净"}</strong>
        </div>
      </div>

      {errorMessage ? <div className="workspace-editor__error">{errorMessage}</div> : null}

      <div className="workspace-editor__surface">
        <ReactFlow<CanvasNode, CanvasEdge>
          key={graphId}
          nodes={deferredNodes}
          edges={deferredEdges}
          nodeTypes={NODE_TYPES}
          onInit={setFlowInstance}
          onNodesChange={handleNodesChange}
          onEdgesChange={handleEdgesChange}
          onConnect={(connection: Connection) => {
            onCommitDocumentUpdate((current) => appendConnection(current, connection));
          }}
          onConnectStart={(_, params: OnConnectStartParams) => {
            const portName = String(params.handleId ?? "");
            const nodeId = String(params.nodeId ?? "");
            const kind = params.handleType === "target" ? "target" : "source";
            if (!portName || !nodeId) {
              setPendingConnection(null);
              return;
            }
            setPendingConnection({ nodeId, portName, kind });
          }}
          onConnectEnd={(event) => {
            if (!pendingConnection || !flowInstance) {
              setPendingConnection(null);
              return;
            }
            const target = event.target as HTMLElement | null;
            const isPaneTarget = Boolean(target?.closest(".react-flow__pane"));
            if (isPaneTarget) {
              const coords = pointerPosition(event);
              const position = flowInstance.screenToFlowPosition({
                x: coords.x,
                y: coords.y,
              });
              onRequestNodeCatalog({
                origin: "connection",
                position,
                connection: {
                  kind: pendingConnection.kind,
                  node_id: pendingConnection.nodeId,
                  port_name: pendingConnection.portName,
                },
              });
            }
            setPendingConnection(null);
          }}
          onNodeDragStart={() => setDragSnapshot(cloneDocument(document))}
          onNodeDragStop={() => {
            if (!dragSnapshot) {
              return;
            }
            if (JSON.stringify(dragSnapshot) !== JSON.stringify(document)) {
              onPushHistorySnapshot(dragSnapshot);
            }
            setDragSnapshot(null);
          }}
          onSelectionChange={handleSelectionChange}
          onPaneClick={(event) => {
            if (!flowInstance || event.detail < 2) {
              return;
            }
            const position = flowInstance.screenToFlowPosition({
              x: event.clientX,
              y: event.clientY,
            });
            onRequestNodeCatalog({
              origin: "canvas",
              position,
            });
          }}
          onError={(message) => onCanvasError(String(message))}
          connectionMode={ConnectionMode.Loose}
          defaultViewport={viewport ?? undefined}
          fitView={!viewport}
          minZoom={0.15}
          maxZoom={1.8}
          deleteKeyCode={["Backspace", "Delete"]}
          attributionPosition="bottom-left"
          className="graph-flow"
        >
          <Background
            gap={24}
            size={1}
            color="rgba(154, 188, 239, 0.18)"
            variant={BackgroundVariant.Dots}
          />
          <MiniMap
            pannable
            zoomable
            className="graph-flow__minimap"
            nodeColor={(node) =>
              node.selected ? "rgba(255, 203, 121, 0.92)" : "rgba(121, 168, 255, 0.7)"
            }
            maskColor="rgba(4, 10, 18, 0.58)"
          />
          <Controls className="graph-flow__controls" showInteractive={false} />
        </ReactFlow>
      </div>
    </section>
  );
}
