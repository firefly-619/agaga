import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Navigate, Route, Routes, useLocation, useNavigate } from "react-router-dom";

import { APP_BRAND_TITLE, modeLabel } from "./appCopy";
import { InspectorPane } from "./components/InspectorPane";
import { NavigationRail } from "./components/NavigationRail";
import { ShellLayout } from "./components/ShellLayout";
import type {
  GraphEditorSessionBridge,
  GraphEditorSessionSnapshot,
  PendingGraphFocusTarget,
} from "./components/graph/graphEditorSession";
import { TopStatusBar } from "./components/TopStatusBar";
import { useServiceEventStream } from "./hooks/useServiceEventStream";
import {
  autoLayoutGraphDocument,
  focusGraph,
  getGraphDocument,
  getGraphInspector,
  getGraphs,
  getGstsArtifactDetail,
  getGstsArtifacts,
  getGstsCompileJobs,
  getGstsProjects,
  getGstsReviewStatus,
  getGstsSourceDetail,
  getGraphNodeCatalog,
  getGraphValidation,
  getMigrationStatus,
  getPublishJobs,
  getResourceSummary,
  getSession,
  getTools,
  saveGraphDocument,
  setCurrentMode,
  setCurrentPackage,
  startGstsCompileJob,
  startPublishJob,
  type GraphDocument,
  type GraphDocumentPayload,
  type GraphFocusEventPayload,
  type GraphFocusRequest,
  type ToolItem,
} from "./lib/api";
import { GraphWorkspacePage } from "./pages/GraphWorkspacePage";
import { MigrationPage } from "./pages/MigrationPage";
import { ServiceConfigurationPage } from "./pages/ServiceConfigurationPage";
import { ToolHubPage } from "./pages/ToolHubPage";
import { useSessionStore } from "./stores/sessionStore";

function extractToolId(pathname: string): string {
  const match = pathname.match(/^\/tools\/([^/]+)/);
  return match?.[1] ?? "";
}

function routeTitle(pathname: string): string {
  if (pathname.startsWith("/migration")) {
    return "Migration Overview";
  }
  if (pathname.startsWith("/service")) {
    return "Service Configuration";
  }
  return pathname.startsWith("/workspace") ? "Graph Review Studio" : "CONTROL_ROOM";
}

function routeDescription(pathname: string): string {
  if (pathname.startsWith("/migration")) {
    return "Archived Stitch baselines, PyQt companion context, and service boundary notes.";
  }
  if (pathname.startsWith("/service")) {
    return "Local endpoint, session payload, connection state, and recent runtime events.";
  }
  if (pathname.startsWith("/workspace")) {
    return "Review genshin-ts TypeScript sources, graph overlays, artifacts, previews, and publish safety.";
  }

  return "Command Deck / UI Authoring Suite";
}

export function normalizeServiceUrl(value: string): string {
  const trimmed = value.trim();
  if (!trimmed) {
    return "";
  }
  if (/^https?:\/\//i.test(trimmed)) {
    return trimmed.replace(/\/+$/, "");
  }
  return `http://${trimmed}`.replace(/\/+$/, "");
}

export function StartupConnectionScreen(props: {
  endpointValue: string;
  onEndpointChange: (value: string) => void;
  onConnect: () => void;
}) {
  const { endpointValue, onEndpointChange, onConnect } = props;

  return (
    <main className="startup startup--connection" data-testid="startup-screen">
      <nav className="startup-rail" aria-label="Startup rail">
        <div className="startup-rail__brand">
          <div className="startup-rail__mark">OS</div>
          <div className="startup-rail__title">OS-CORE</div>
          <div className="startup-rail__version">V1.0.4-STABLE</div>
        </div>
        <div className="startup-rail__icons" aria-hidden="true">
          <span className="material-symbols-outlined">folder_open</span>
          <span className="material-symbols-outlined">account_tree</span>
          <span className="material-symbols-outlined">terminal</span>
          <span className="material-symbols-outlined">inventory_2</span>
          <span className="material-symbols-outlined">hub</span>
        </div>
        <button type="button" className="startup-rail__infect" disabled>
          <span className="material-symbols-outlined">bolt</span>
          <small>INFECT</small>
        </button>
      </nav>

      <section className="startup-oscore" aria-labelledby="startup-title">
        <div className="startup-oscore__decor startup-oscore__decor--left">
          [SYS] BOOT_SEQ: 0x8F92A_INIT<br />
          [SYS] MODE: WORKSHOP_ISOLATION<br />
          [ENV] KERNEL: <span>LOCKED</span>
        </div>
        <div className="startup-oscore__decor startup-oscore__decor--right">
          UPLINK_STATUS: NULL<br />
          LATENCY_GTE: -- ms<br />
          LOCAL_PORT: SCANNING
        </div>

        <form
          className="startup-connection-panel"
          data-testid="service-configuration"
          onSubmit={(event) => {
            event.preventDefault();
            onConnect();
          }}
        >
          <label className="startup-connection-panel__hidden-field">
            <span>FastAPI 服务 URL</span>
            <input
              value={endpointValue}
              onChange={(event) => onEndpointChange(event.target.value)}
              placeholder="http://127.0.0.1:8765"
              autoFocus
            />
          </label>
          <div className="startup-connection-panel__edge" />
          <div className="startup-connection-panel__header">
            <div className="startup-connection-panel__icon">
              <span className="material-symbols-outlined">cable</span>
            </div>
            <div>
              <h1 id="startup-title">Connecting to local service...</h1>
              <p>Establishing secure shell environment</p>
            </div>
          </div>

          <div className="startup-diagnostic">
            <div className="startup-diagnostic__status">
              <span />
              <strong>CONNECTION PENDING</strong>
              <em>ERR_NO_URL</em>
            </div>
            <div className="startup-diagnostic__warning">
              <b className="material-symbols-outlined">warning</b>
              <p>
                Service URL not yet injected.<br />
                <span>Awaiting payload configuration from primary process before proceeding with connection handshake.</span>
              </p>
            </div>
            <div className="startup-diagnostic__progress" aria-hidden="true">
              <i />
              <i />
              <i />
              <i />
              <i />
              <i />
            </div>
            <div className="startup-diagnostic__labels">
              <span>INIT</span>
              <span>HANDSHAKE</span>
              <span>READY</span>
            </div>
          </div>

          <div className="startup-log" aria-label="Startup log">
            <span>[08:42:11.001]</span> &gt; Bootstrapping OS-CORE V1.0.4<br />
            <span>[08:42:11.045]</span> &gt; Mounting virtual filesystem... OK<br />
            <span>[08:42:11.120]</span> &gt; Initializing diagnostic protocols... OK<br />
            <span>[08:42:11.305]</span> &gt; Attempting to resolve local registry...<br />
            <span>[08:42:15.002]</span> <b>&gt; WARN: Primary daemon unresponsive.</b><br />
            <span>[08:42:15.003]</span> &gt; HALTED: Missing target service URL.
          </div>

          <div className="startup-connection-panel__footer">
            <button type="submit" className="startup-retry" aria-label="连接服务">
              <span className="material-symbols-outlined" aria-hidden="true">refresh</span>
              RETRY CONNECTION
            </button>
          </div>
        </form>
      </section>
    </main>
  );
}

export default function App() {
  const queryClient = useQueryClient();
  const navigate = useNavigate();
  const location = useLocation();

  const serviceUrl = useSessionStore((state) => state.serviceUrl);
  const selectedGraphId = useSessionStore((state) => state.selectedGraphId);
  const activeToolId = useSessionStore((state) => state.activeToolId);
  const recentEvents = useSessionStore((state) => state.recentEvents);
  const setServiceUrl = useSessionStore((state) => state.setServiceUrl);
  const setSelectedGraphId = useSessionStore((state) => state.setSelectedGraphId);
  const setActiveToolId = useSessionStore((state) => state.setActiveToolId);
  const pushEvent = useSessionStore((state) => state.pushEvent);

  const [graphKeyword, setGraphKeyword] = useState("");
  const [statusText, setStatusText] = useState("正在预热新版 Electron 壳体。");
  const [manualServiceUrl, setManualServiceUrl] = useState("http://127.0.0.1:8765");
  const [pendingGraphFocusTarget, setPendingGraphFocusTarget] = useState<PendingGraphFocusTarget | null>(null);
  const [graphEditorSession, setGraphEditorSession] = useState<GraphEditorSessionSnapshot | null>(null);
  const [graphEditorBridge, setGraphEditorBridge] = useState<GraphEditorSessionBridge | null>(null);
  const [selectedGstsArtifactId, setSelectedGstsArtifactId] = useState("");
  const [selectedGstsSource, setSelectedGstsSource] = useState<{ projectId: string; sourceId: string } | null>(null);

  const sessionQuery = useQuery({
    queryKey: ["session", serviceUrl],
    queryFn: () => getSession(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const summaryQuery = useQuery({
    queryKey: ["summary", serviceUrl, sessionQuery.data?.current_package_id],
    queryFn: () => getResourceSummary(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const graphsQuery = useQuery({
    queryKey: ["graphs", serviceUrl, sessionQuery.data?.current_package_id],
    queryFn: () => getGraphs(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const toolsQuery = useQuery({
    queryKey: ["tools", serviceUrl],
    queryFn: () => getTools(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const migrationQuery = useQuery({
    queryKey: ["migration-status", serviceUrl],
    queryFn: () => getMigrationStatus(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const gstsStatusQuery = useQuery({
    queryKey: ["gsts-review-status", serviceUrl],
    queryFn: () => getGstsReviewStatus(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const gstsProjectsQuery = useQuery({
    queryKey: ["gsts-review-projects", serviceUrl],
    queryFn: () => getGstsProjects(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const gstsSourceDetailQuery = useQuery({
    queryKey: ["gsts-source-detail", serviceUrl, selectedGstsSource?.projectId, selectedGstsSource?.sourceId],
    queryFn: () =>
      getGstsSourceDetail(
        serviceUrl,
        selectedGstsSource?.projectId ?? "",
        selectedGstsSource?.sourceId ?? "",
      ),
    enabled: Boolean(serviceUrl && selectedGstsSource?.projectId && selectedGstsSource?.sourceId),
  });
  const gstsArtifactsQuery = useQuery({
    queryKey: ["gsts-review-artifacts", serviceUrl],
    queryFn: () => getGstsArtifacts(serviceUrl),
    enabled: Boolean(serviceUrl),
  });
  const gstsArtifactDetailQuery = useQuery({
    queryKey: ["gsts-artifact-detail", serviceUrl, selectedGstsArtifactId],
    queryFn: () => getGstsArtifactDetail(serviceUrl, selectedGstsArtifactId),
    enabled: Boolean(serviceUrl && selectedGstsArtifactId),
  });
  const gstsCompileJobsQuery = useQuery({
    queryKey: ["gsts-compile-jobs", serviceUrl],
    queryFn: () => getGstsCompileJobs(serviceUrl),
    enabled: Boolean(serviceUrl),
    refetchInterval: 2500,
  });

  const bindPendingFocusTarget = (payload: GraphFocusEventPayload) => {
    setPendingGraphFocusTarget((current) => ({
      graph_id: payload.graph_id,
      selection: payload.selection,
      viewport: payload.viewport,
      origin: payload.origin,
      source_mode: payload.source_mode,
      revision: (current?.revision ?? 0) + 1,
    }));
  };

  const connectionState = useServiceEventStream({
    serviceUrl,
    queryClient,
    onEvent: pushEvent,
    onStatusTextChange: setStatusText,
    onFocusRequested: bindPendingFocusTarget,
  });

  const publishJobsQuery = useQuery({
    queryKey: ["publish-jobs", serviceUrl],
    queryFn: () => getPublishJobs(serviceUrl),
    enabled: Boolean(serviceUrl),
    refetchInterval: connectionState === "degraded" ? 5000 : false,
  });
  const inspectorQuery = useQuery({
    queryKey: ["graph-inspector", serviceUrl, selectedGraphId],
    queryFn: () => getGraphInspector(serviceUrl, selectedGraphId),
    enabled: Boolean(serviceUrl && selectedGraphId),
  });
  const graphDocumentQuery = useQuery({
    queryKey: ["graph-document", serviceUrl, selectedGraphId],
    queryFn: () => getGraphDocument(serviceUrl, selectedGraphId),
    enabled: Boolean(serviceUrl && selectedGraphId),
  });
  const validationQuery = useQuery({
    queryKey: ["graph-validation", serviceUrl, selectedGraphId],
    queryFn: () => getGraphValidation(serviceUrl, selectedGraphId),
    enabled: Boolean(serviceUrl && selectedGraphId),
  });

  const packageMutation = useMutation({
    mutationFn: (packageId: string) => setCurrentPackage(serviceUrl, packageId),
    onSuccess: (payload) => {
      setStatusText(`工作区包已切换到 ${payload.current_package_name}。`);
      void queryClient.invalidateQueries({ queryKey: ["session", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["summary", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["graphs", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["graph-document", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["graph-inspector", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["graph-validation", serviceUrl] });
    },
  });
  const modeMutation = useMutation({
    mutationFn: (mode: string) => setCurrentMode(serviceUrl, mode),
    onSuccess: (payload) => {
      setStatusText(`当前模式已锁定为 ${payload.current_mode}。`);
      void queryClient.invalidateQueries({ queryKey: ["session", serviceUrl] });
    },
  });
  const graphFocusMutation = useMutation({
    mutationFn: (request: GraphFocusRequest) => focusGraph(serviceUrl, request.graph_id, request),
    onSuccess: (payload) => {
      bindPendingFocusTarget({
        graph_id: payload.graph_id,
        selection: payload.selection,
        viewport: payload.viewport,
        origin: payload.request.origin,
        source_mode: payload.request.source_mode,
      });
      setStatusText(`已在壳体工作区聚焦 ${payload.graph_id}。`);
    },
  });
  const graphSaveMutation = useMutation({
    mutationFn: ({
      graphId,
      document,
      documentMtime,
    }: {
      graphId: string;
      document: GraphDocument;
      documentMtime?: number | null;
    }) =>
      saveGraphDocument(serviceUrl, graphId, {
        document,
        document_mtime: documentMtime,
      }),
    onSuccess: (payload) => {
      setStatusText(`蓝图 ${payload.graph_id} 已保存回 Python 真源。`);
      queryClient.setQueryData<GraphDocumentPayload | undefined>(
        ["graph-document", serviceUrl, payload.graph_id],
        (current) =>
          current
            ? {
                ...current,
                document: payload.document,
                document_mtime: payload.document_mtime ?? current.document_mtime,
              }
            : current,
      );
      queryClient.setQueryData(["graph-validation", serviceUrl, payload.graph_id], payload.validation);
      void queryClient.invalidateQueries({ queryKey: ["graphs", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["graph-inspector", serviceUrl, payload.graph_id] });
    },
  });
  const autoLayoutMutation = useMutation({
    mutationFn: ({ graphId, document }: { graphId: string; document: GraphDocument }) =>
      autoLayoutGraphDocument(serviceUrl, graphId, { document }),
    onSuccess: (payload) => {
      setStatusText(`已为 ${payload.graph_id} 准备自动布局。确认排列后保存画布。`);
    },
  });
  const publishMutation = useMutation({
    mutationFn: (graphId: string) =>
      startPublishJob(serviceUrl, {
        graph_id: graphId,
        mode: "compile-inject",
      }),
    onSuccess: (payload) => {
      setStatusText(`已为 ${payload.job.graph_id} 创建发布任务。`);
      void queryClient.invalidateQueries({ queryKey: ["publish-jobs", serviceUrl] });
    },
  });
  const gstsCompileMutation = useMutation({
    mutationFn: (projectId: string) => startGstsCompileJob(serviceUrl, projectId),
    onSuccess: (payload) => {
      setStatusText(`genshin-ts compile-only queued: ${payload.job.project_name} (--noinject).`);
      void queryClient.invalidateQueries({ queryKey: ["gsts-compile-jobs", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["gsts-review-artifacts", serviceUrl] });
      void queryClient.invalidateQueries({ queryKey: ["gsts-review-status", serviceUrl] });
    },
  });

  const graphs = graphsQuery.data?.items ?? [];
  const tools = toolsQuery.data?.tools ?? [];
  const publishJobs = publishJobsQuery.data?.jobs ?? [];
  const gstsProjects = gstsProjectsQuery.data?.projects ?? [];
  const gstsArtifacts = gstsArtifactsQuery.data?.artifacts ?? [];
  const gstsCompileJobs = gstsCompileJobsQuery.data?.jobs ?? [];
  const routeToolId = extractToolId(location.pathname);
  const latestGstsCompileJob = gstsCompileJobs[0] ?? null;
  const latestGstsCompileTerminalKey =
    latestGstsCompileJob &&
    ["completed", "failed"].includes(latestGstsCompileJob.status)
      ? `${latestGstsCompileJob.job_id}:${latestGstsCompileJob.status}:${latestGstsCompileJob.updated_at}`
      : "";

  const filteredGraphs = useMemo(() => {
    const keyword = graphKeyword.trim().toLowerCase();
    if (!keyword) {
      return graphs;
    }

    return graphs.filter((item) => {
      const haystacks = [item.graph_id, item.name, item.description, item.folder_path]
        .filter(Boolean)
        .join(" ")
        .toLowerCase();
      return haystacks.includes(keyword);
    });
  }, [graphKeyword, graphs]);

  const selectedTool = useMemo(() => {
    const toolId = routeToolId || activeToolId;
    if (!toolId) {
      return null;
    }
    return tools.find((item) => item.tool_id === toolId) ?? null;
  }, [activeToolId, routeToolId, tools]);

  const focusGraphInWorkspace = async (request: GraphFocusRequest, statusMessage?: string) => {
    if (!request.graph_id) {
      return;
    }
    if (
      request.package_id &&
      request.package_id !== sessionQuery.data?.current_package_id &&
      !packageMutation.isPending
    ) {
      await packageMutation.mutateAsync(request.package_id);
    }
    setSelectedGraphId(request.graph_id);
    navigate("/workspace");
    setStatusText(statusMessage || `已在壳体画布中聚焦 ${request.graph_id}。`);
    try {
      await graphFocusMutation.mutateAsync({
        ...request,
        package_id: request.package_id ?? sessionQuery.data?.current_package_id ?? "",
        source_mode: request.source_mode ?? sessionQuery.data?.current_mode ?? "",
      });
    } catch (error) {
      setStatusText(error instanceof Error ? error.message : `聚焦 ${request.graph_id} 失败。`);
    }
  };

  useEffect(() => {
    if (!selectedGraphId && graphs.length > 0) {
      setSelectedGraphId(graphs[0].graph_id);
    }
  }, [graphs, selectedGraphId, setSelectedGraphId]);

  useEffect(() => {
    if (!activeToolId && tools.length > 0) {
      setActiveToolId(tools[0].tool_id);
    }
  }, [activeToolId, setActiveToolId, tools]);

  useEffect(() => {
    if (!latestGstsCompileTerminalKey) {
      return;
    }
    void queryClient.invalidateQueries({ queryKey: ["gsts-review-artifacts", serviceUrl] });
    void queryClient.invalidateQueries({ queryKey: ["gsts-review-projects", serviceUrl] });
    void queryClient.invalidateQueries({ queryKey: ["gsts-review-status", serviceUrl] });
  }, [latestGstsCompileTerminalKey, queryClient, serviceUrl]);

  useEffect(() => {
    if (selectedGstsArtifactId && gstsArtifacts.some((artifact) => artifact.artifact_id === selectedGstsArtifactId)) {
      return;
    }
    setSelectedGstsArtifactId(gstsArtifacts[0]?.artifact_id ?? "");
  }, [gstsArtifacts, selectedGstsArtifactId]);

  useEffect(() => {
    if (
      selectedGstsSource &&
      gstsProjects.some((project) =>
        project.project_id === selectedGstsSource.projectId &&
        project.entries.some((entry) => entry.source_id === selectedGstsSource.sourceId),
      )
    ) {
      return;
    }
    const firstProject = gstsProjects.find((project) => project.entries.length > 0);
    const firstEntry = firstProject?.entries[0] ?? null;
    setSelectedGstsSource(
      firstProject && firstEntry
        ? {
            projectId: firstProject.project_id,
            sourceId: firstEntry.source_id,
          }
        : null,
    );
  }, [gstsProjects, selectedGstsSource]);

  const handleToolAction = async (tool: ToolItem) => {
    setActiveToolId(tool.tool_id);

    if (tool.surface === "embedded") {
      navigate(`/tools/${tool.tool_id}`);
      setStatusText(`已打开内嵌工具面板：${tool.title}。`);
      return;
    }

    if (tool.surface === "external" && tool.url) {
      await window.electronShell?.openExternal(tool.url);
      setStatusText(`已在系统浏览器中打开 ${tool.title}。`);
      return;
    }

    if (tool.command?.length) {
      await window.electronShell?.copyText(tool.command.join(" "));
      setStatusText(`已复制 ${tool.title} 的本地命令链路。`);
      navigate(`/tools/${tool.tool_id}`);
      return;
    }

    navigate(`/tools/${tool.tool_id}`);
    setStatusText(tool.availability_reason || `${tool.title} 尚未接入实时启动链路。`);
  };

  const currentModeLabel =
    modeLabel(
      sessionQuery.data?.current_mode ?? "template",
      sessionQuery.data?.available_modes.find((item) => item.id === sessionQuery.data?.current_mode)?.label,
    );

  if (!serviceUrl) {
    return (
      <StartupConnectionScreen
        endpointValue={manualServiceUrl}
        onEndpointChange={setManualServiceUrl}
        onConnect={() => {
          const nextServiceUrl = normalizeServiceUrl(manualServiceUrl);
          if (nextServiceUrl) {
            setStatusText(`正在连接 ${nextServiceUrl}。`);
            setServiceUrl(nextServiceUrl);
          }
        }}
      />
    );
  }

  return (
    <ShellLayout
      navigation={
        <NavigationRail
          currentPackageName={sessionQuery.data?.current_package_name ?? "正在加载包"}
          currentPackageId={sessionQuery.data?.current_package_id ?? ""}
          packages={sessionQuery.data?.packages ?? []}
          currentMode={sessionQuery.data?.current_mode ?? "template"}
          modes={sessionQuery.data?.available_modes ?? []}
          activeToolId={routeToolId || activeToolId}
          activePath={location.pathname}
          tools={tools}
          onPackageChange={(packageId) => packageMutation.mutate(packageId)}
          onModeSelect={(modeId) => {
            modeMutation.mutate(modeId);
            navigate("/workspace");
          }}
          onWorkspaceSelect={() => navigate("/workspace")}
          onServiceSelect={() => navigate("/service")}
          onMigrationSelect={() => navigate("/migration")}
          onToolSelect={(toolId) => {
            setActiveToolId(toolId);
            navigate(`/tools/${toolId}`);
          }}
          onToolHubSelect={() => navigate("/tools")}
        />
      }
      topbar={
        <TopStatusBar
          routeTitle={routeTitle(location.pathname)}
          routeDescription={routeDescription(location.pathname)}
          currentPackageName={sessionQuery.data?.current_package_name ?? "正在加载包"}
          currentModeLabel={currentModeLabel}
          connectionState={connectionState}
          statusText={statusText}
          selectedGraphId={selectedGraphId}
          onOpenGraph={() => {
            if (!selectedGraphId) {
              return;
            }
            void focusGraphInWorkspace(
              {
                graph_id: selectedGraphId,
                origin: "topbar",
              },
              `已在壳体工作区聚焦 ${selectedGraphId}。`,
            );
          }}
          openGraphDisabled={!selectedGraphId}
        />
      }
      inspector={
        <InspectorPane
          selectedTool={location.pathname.startsWith("/tools") ? selectedTool : null}
          graphInspector={location.pathname.startsWith("/workspace") ? inspectorQuery.data : undefined}
          graphValidation={location.pathname.startsWith("/workspace") ? validationQuery.data : undefined}
          editorSession={location.pathname.startsWith("/workspace") ? graphEditorSession : null}
          editorBridge={location.pathname.startsWith("/workspace") ? graphEditorBridge : null}
          serviceContext={
            location.pathname.startsWith("/service")
              ? {
                  serviceUrl,
                  connectionState,
                  statusText,
                }
              : null
          }
          onFocusGraphRequest={(request) => void focusGraphInWorkspace(request)}
        />
      }
    >
      <Routes>
        <Route path="/" element={<Navigate to="/tools" replace />} />
        <Route
          path="/tools"
          element={
            <ToolHubPage
              tools={tools}
              activeToolId={selectedTool?.tool_id ?? activeToolId}
              onSelectTool={(toolId) => {
                setActiveToolId(toolId);
                navigate(`/tools/${toolId}`);
              }}
              onActionTool={handleToolAction}
            />
          }
        />
        <Route
          path="/tools/:toolId"
          element={
            <ToolHubPage
              tools={tools}
              activeToolId={selectedTool?.tool_id ?? routeToolId}
              onSelectTool={(toolId) => {
                setActiveToolId(toolId);
                navigate(`/tools/${toolId}`);
              }}
              onActionTool={handleToolAction}
            />
          }
        />
        <Route
          path="/workspace"
          element={
            <GraphWorkspacePage
              summary={summaryQuery.data?.summary ?? {}}
              graphs={filteredGraphs}
              selectedGraphId={selectedGraphId}
              graphDocument={graphDocumentQuery.data ?? null}
              graphValidation={validationQuery.data}
              pendingFocusTarget={pendingGraphFocusTarget}
              graphKeyword={graphKeyword}
              onKeywordChange={setGraphKeyword}
              onSelectGraph={setSelectedGraphId}
              onFocusGraph={(request) => void focusGraphInWorkspace(request)}
              onSaveDocument={(document, documentMtime) =>
                graphSaveMutation.mutateAsync({
                  graphId: selectedGraphId,
                  document,
                  documentMtime,
                })
              }
              onAutoLayoutDocument={(document) =>
                autoLayoutMutation.mutateAsync({
                  graphId: selectedGraphId,
                  document,
                })
              }
              onLoadNodeCatalog={(graphId) => getGraphNodeCatalog(serviceUrl, graphId)}
              onReloadGraphDocument={async (graphId) => {
                await queryClient.fetchQuery({
                  queryKey: ["graph-document", serviceUrl, graphId],
                  queryFn: () => getGraphDocument(serviceUrl, graphId),
                });
                await queryClient.fetchQuery({
                  queryKey: ["graph-validation", serviceUrl, graphId],
                  queryFn: () => getGraphValidation(serviceUrl, graphId),
                });
              }}
              onPublishGraph={(graphId) => publishMutation.mutate(graphId)}
              busy={
                graphFocusMutation.isPending ||
                publishMutation.isPending ||
                graphSaveMutation.isPending ||
                autoLayoutMutation.isPending
              }
              autoLayoutPending={autoLayoutMutation.isPending}
              publishJobs={publishJobs.slice(0, 6)}
              onRevealPath={(targetPath) => window.electronShell?.revealPath(targetPath)}
              onSessionSnapshotChange={setGraphEditorSession}
              onSessionBridgeChange={setGraphEditorBridge}
              gstsStatus={gstsStatusQuery.data}
              gstsProjects={gstsProjects}
              selectedGstsSource={selectedGstsSource}
              gstsSourceDetail={gstsSourceDetailQuery.data ?? null}
              gstsSourceDetailPending={gstsSourceDetailQuery.isFetching}
              onSelectGstsSource={setSelectedGstsSource}
              gstsArtifacts={gstsArtifacts}
              selectedGstsArtifactId={selectedGstsArtifactId}
              gstsArtifactDetail={gstsArtifactDetailQuery.data ?? null}
              gstsArtifactDetailPending={gstsArtifactDetailQuery.isFetching}
              onSelectGstsArtifact={setSelectedGstsArtifactId}
              gstsCompileJobs={gstsCompileJobs.slice(0, 8)}
              gstsCompilePending={gstsCompileMutation.isPending}
              onCompileGstsProject={(projectId) => gstsCompileMutation.mutate(projectId)}
              tools={tools}
              onOpenTool={handleToolAction}
            />
          }
        />
        <Route
          path="/migration"
          element={<MigrationPage status={migrationQuery.data} />}
        />
        <Route
          path="/service"
          element={
            <ServiceConfigurationPage
              serviceUrl={serviceUrl}
              connectionState={connectionState}
              statusText={statusText}
              session={sessionQuery.data}
              recentEvents={recentEvents}
              onServiceUrlChange={(nextServiceUrl) => {
                const normalized = normalizeServiceUrl(nextServiceUrl);
                setServiceUrl(normalized);
                setStatusText(`服务端点已更新为 ${normalized}。`);
              }}
            />
          }
        />
        <Route path="*" element={<Navigate to="/tools" replace />} />
      </Routes>
    </ShellLayout>
  );
}
