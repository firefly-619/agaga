import type {
  GraphDocument,
  GraphDocumentEdge,
  GraphDocumentNode,
  GraphNodeCatalogPayload,
  GraphSelectionState,
  GraphValidationIssue,
  GraphViewportState,
} from "../../lib/api";

export type GraphSaveState =
  | "clean"
  | "dirty"
  | "saving"
  | "save_error"
  | "conflict"
  | "reloading";

export type PendingGraphFocusTarget = {
  graph_id: string;
  selection: GraphSelectionState;
  viewport: GraphViewportState;
  revision: number;
  origin?: string;
  source_mode?: string;
};

export type GraphNodeInsertConnection = {
  kind: "source" | "target";
  node_id: string;
  port_name: string;
};

export type GraphNodeInsertContext = {
  origin: "toolbar" | "canvas" | "connection";
  position?: {
    x: number;
    y: number;
  };
  connection?: GraphNodeInsertConnection | null;
};

export type GraphEditorSessionSnapshot = {
  graphId: string;
  graphName: string;
  draftDocument: GraphDocument | null;
  documentMtime?: number | null;
  selection: GraphSelectionState;
  focusedNode: GraphDocumentNode | null;
  focusedEdge: GraphDocumentEdge | null;
  saveState: GraphSaveState;
  issueCount: number;
  validationIssues: GraphValidationIssue[];
  hasUnsavedChanges: boolean;
  errorMessage: string;
  nodeCatalog: GraphNodeCatalogPayload | null;
};

export type GraphEditorSessionBridge = {
  updateNodeField: (field: "title" | "custom_comment" | "inline_comment", value: string) => void;
  updateNodeInputConstant: (portName: string, value: string) => void;
  reloadServerCopy: () => Promise<void>;
  discardLocalDraft: () => void;
  retrySaveAfterReload: () => Promise<void>;
};
