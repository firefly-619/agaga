import {
  APP_BRAND_SUBTITLE,
  APP_BRAND_TITLE,
  modeLabel,
  toolGroupLabel,
  toolSurfaceLabel,
} from "../appCopy";
import type { SessionMode, SessionPackage, ToolItem } from "../lib/api";

const MODE_CAPTIONS: Record<string, string> = {
  template: "模板与源资产",
  placement: "摆放与场景定位",
  combat: "战斗预设与逻辑连线",
  management: "管理界面与工具",
  project: "项目范围与切换",
  packages: "包范围与切换",
  composite: "组合逻辑与复用",
  graph_library: "蓝图库与搜索",
  validation: "校验与问题检查",
  todo: "任务链与执行备注",
};

function modeCaption(modeId: string): string {
  return MODE_CAPTIONS[modeId] ?? modeId.replaceAll("_", " / ");
}

function modeIcon(modeId: string): string {
  const icons: Record<string, string> = {
    template: "folder_open",
    placement: "place_item",
    combat: "sports_martial_arts",
    management: "manage_accounts",
    project: "inventory_2",
    packages: "deployed_code",
    composite: "view_comfy",
    graph_library: "account_tree",
    validation: "rule_settings",
    todo: "task_alt",
  };
  return icons[modeId] ?? "radio_button_unchecked";
}

function toolIcon(tool: ToolItem): string {
  if (tool.surface === "embedded") {
    return tool.group === "authoring" ? "design_services" : "web_asset";
  }
  if (tool.surface === "native") {
    return "terminal";
  }
  if (tool.surface === "external") {
    return "open_in_browser";
  }
  return "pending";
}

export function NavigationRail(props: {
  currentPackageName: string;
  currentPackageId: string;
  packages: SessionPackage[];
  currentMode: string;
  modes: SessionMode[];
  activeToolId: string;
  activePath: string;
  tools: ToolItem[];
  onPackageChange: (packageId: string) => void;
  onModeSelect: (modeId: string) => void;
  onWorkspaceSelect: () => void;
  onServiceSelect: () => void;
  onMigrationSelect: () => void;
  onToolSelect: (toolId: string) => void;
  onToolHubSelect: () => void;
}) {
  const {
    currentPackageName,
    currentPackageId,
    packages,
    currentMode,
    modes,
    activeToolId,
    activePath,
    tools,
    onPackageChange,
    onModeSelect,
    onWorkspaceSelect,
    onServiceSelect,
    onMigrationSelect,
    onToolSelect,
    onToolHubSelect,
  } = props;

  const isWorkspaceActive = activePath.startsWith("/workspace");
  const isServiceActive = activePath.startsWith("/service");
  const isMigrationActive = activePath.startsWith("/migration");
  const isToolHubActive = activePath.startsWith("/tools");

  return (
    <aside className="sidebar" data-testid="navigation-rail">
      <div className="sidebar__brand-card">
        <div className="brand-mark">MWW</div>
        <div className="sidebar__brand-copy">
          <div className="sidebar__brand-kicker">Miliastra 工坊</div>
          <div className="sidebar__brand-title">{APP_BRAND_TITLE}</div>
          <div className="sidebar__brand-subtitle">{APP_BRAND_SUBTITLE}</div>
        </div>
      </div>

      <section className="sidebar__section">
        <div className="sidebar__section-head">
          <div className="sidebar__label">包范围</div>
          <div className="sidebar__section-count">实时</div>
        </div>
        <div className="sidebar__session">{currentPackageName}</div>
        <select
          className="sidebar__select"
          value={currentPackageId}
          onChange={(event) => onPackageChange(event.target.value)}
        >
          {packages.map((item) => (
            <option key={item.package_id} value={item.package_id}>
              {item.name}
            </option>
          ))}
        </select>
      </section>

      <section className="sidebar__section">
        <div className="sidebar__section-head">
          <div className="sidebar__label">控制室</div>
          <div className="sidebar__section-count">{modes.length + 1} 个视图</div>
        </div>
        <div className="sidebar__nav">
          <button
            type="button"
            data-testid="nav-workspace"
            className={`sidebar__nav-item ${isWorkspaceActive ? "is-active" : ""}`}
            onClick={onWorkspaceSelect}
          >
            <span className="sidebar__nav-icon material-symbols-outlined" aria-hidden="true">account_tree</span>
            <span className="sidebar__nav-copy">
              <span className="sidebar__nav-title">Graph Review Studio</span>
              <span className="sidebar__nav-caption">
                TypeScript source review, graph overlay, preview, and publish safety.
              </span>
            </span>
            <span className="sidebar__nav-badge">gsts</span>
          </button>
          <button
            type="button"
            data-testid="nav-service"
            className={`sidebar__nav-item ${isServiceActive ? "is-active" : ""}`}
            onClick={onServiceSelect}
          >
            <span className="sidebar__nav-icon material-symbols-outlined" aria-hidden="true">sensors</span>
            <span className="sidebar__nav-copy">
              <span className="sidebar__nav-title">服务配置</span>
              <span className="sidebar__nav-caption">
                查看本地端点、握手状态和事件流。
              </span>
            </span>
            <span className="sidebar__nav-badge">服务</span>
          </button>
          <button
            type="button"
            data-testid="nav-migration"
            className={`sidebar__nav-item ${isMigrationActive ? "is-active" : ""}`}
            onClick={onMigrationSelect}
          >
            <span className="sidebar__nav-icon material-symbols-outlined" aria-hidden="true">sync_alt</span>
            <span className="sidebar__nav-copy">
              <span className="sidebar__nav-title">迁移总览</span>
              <span className="sidebar__nav-caption">
                跟踪 Stitch 视觉门禁、PyQt 并行回退和 API 覆盖。
              </span>
            </span>
            <span className="sidebar__nav-badge">迁移</span>
          </button>
          {modes.map((mode) => (
            <button
              type="button"
              key={mode.id}
              className={`sidebar__nav-item ${isWorkspaceActive && currentMode === mode.id ? "is-active" : ""}`}
              onClick={() => onModeSelect(mode.id)}
            >
              <span className="sidebar__nav-icon material-symbols-outlined" aria-hidden="true">
                {modeIcon(mode.id)}
              </span>
              <span className="sidebar__nav-copy">
                <span className="sidebar__nav-title">{modeLabel(mode.id, mode.label)}</span>
                <span className="sidebar__nav-caption">{modeCaption(mode.id)}</span>
              </span>
              <span className="sidebar__nav-badge">{mode.id}</span>
            </button>
          ))}
        </div>
      </section>

      <section className="sidebar__section">
        <div className="sidebar__section-head">
          <div className="sidebar__label">工具面板</div>
          <div className="sidebar__section-count">{tools.length} 条链路</div>
        </div>
        <div className="sidebar__nav">
          <button
            type="button"
            data-testid="nav-tool-hub"
            className={`sidebar__nav-item ${isToolHubActive && !activeToolId ? "is-active" : ""}`}
            onClick={onToolHubSelect}
          >
            <span className="sidebar__nav-icon material-symbols-outlined" aria-hidden="true">inventory_2</span>
            <span className="sidebar__nav-copy">
              <span className="sidebar__nav-title">工坊仪表盘</span>
              <span className="sidebar__nav-caption">
                在一块面板里查看预览、创作和运行界面。
              </span>
            </span>
            <span className="sidebar__nav-badge">中心</span>
          </button>
          {tools.map((tool) => (
            <button
              type="button"
              key={tool.tool_id}
              className={`sidebar__nav-item ${
                isToolHubActive && activeToolId === tool.tool_id ? "is-active" : ""
              }`}
              onClick={() => onToolSelect(tool.tool_id)}
            >
              <span className="sidebar__nav-icon material-symbols-outlined" aria-hidden="true">
                {toolIcon(tool)}
              </span>
              <span className="sidebar__nav-copy">
                <span className="sidebar__nav-title">{tool.title}</span>
                <span className="sidebar__nav-caption">
                  {toolGroupLabel(tool.group || "preview")} / {toolSurfaceLabel(tool.surface || tool.kind)}
                </span>
              </span>
              <span className="sidebar__nav-badge">{toolSurfaceLabel(tool.surface || tool.kind)}</span>
            </button>
          ))}
        </div>
      </section>
    </aside>
  );
}
