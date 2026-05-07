export const APP_BRAND_TITLE = "Miliastra 奇境工坊";
export const APP_BRAND_SUBTITLE = "工作台壳体";

export const SUMMARY_LABELS: Record<string, string> = {
  templates: "模板",
  instances: "实例",
  graphs: "蓝图",
  player_templates: "玩家模板",
  player_classes: "玩家职业",
  skills: "技能",
  items: "物品",
  signals: "信号",
  ui_layouts: "UI 布局",
};

export const TOOL_GROUP_LABELS: Record<string, string> = {
  preview: "预览界面",
  authoring: "创作工具",
  runtime: "运行链路",
};

export const TOOL_SURFACE_LABELS: Record<string, string> = {
  embedded: "内嵌",
  external: "外部",
  native: "本地",
  planned: "规划中",
};

export const MODE_LABELS: Record<string, string> = {
  template: "模板",
  placement: "摆放",
  combat: "战斗",
  management: "管理",
  project: "项目",
  packages: "包",
  composite: "组合",
  graph_library: "蓝图库",
  validation: "校验",
  todo: "待办",
};

export const TOOL_GROUP_PITCHES: Record<string, string> = {
  preview: "先从实时输出进入，再切到需要处理的界面。",
  authoring: "把编辑入口、画布工具和装配步骤收进同一个工坊壳体。",
  runtime: "把本地命令链和运行路径放进同一张操作视图。",
};

export const TOOL_SURFACE_HINTS: Record<string, string> = {
  embedded: "直接在壳体面板内运行。",
  external: "在系统浏览器中打开。",
  native: "复制命令，保留现有本地链路。",
  planned: "在接入实时入口前显示链路说明。",
};

export function summaryLabel(key: string): string {
  return SUMMARY_LABELS[key] ?? key.replace(/_/g, " ");
}

export function toolGroupLabel(key: string): string {
  return TOOL_GROUP_LABELS[key] ?? key;
}

export function toolSurfaceLabel(key: string): string {
  return TOOL_SURFACE_LABELS[key] ?? key;
}

export function modeLabel(id: string, fallback?: string): string {
  return MODE_LABELS[id] ?? fallback ?? id.replaceAll("_", " / ");
}

export function toolGroupPitch(key: string): string {
  return TOOL_GROUP_PITCHES[key] ?? "把高频入口集中在一个面向操作者的壳体里。";
}

export function toolSurfaceHint(key: string): string {
  return TOOL_SURFACE_HINTS[key] ?? "通过当前接入链路进入。";
}
