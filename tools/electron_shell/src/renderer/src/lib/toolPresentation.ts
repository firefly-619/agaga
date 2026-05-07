import { toolGroupLabel, toolSurfaceLabel } from "../appCopy";
import type { ToolItem } from "./api";

const GROUP_ORDER = ["preview", "authoring", "runtime"];

export type ToolGroup = {
  id: string;
  label: string;
  tools: ToolItem[];
};

export function sortTools(tools: ToolItem[]): ToolItem[] {
  return [...tools].sort((left, right) => {
    const orderDiff = (left.sort_order ?? 0) - (right.sort_order ?? 0);
    if (orderDiff !== 0) {
      return orderDiff;
    }
    return left.title.localeCompare(right.title, "en");
  });
}

export function groupTools(tools: ToolItem[]): ToolGroup[] {
  const grouped = new Map<string, ToolItem[]>();
  for (const tool of sortTools(tools)) {
    const key = tool.group || "preview";
    const bucket = grouped.get(key) ?? [];
    bucket.push(tool);
    grouped.set(key, bucket);
  }

  return [...grouped.entries()]
    .sort(([left], [right]) => GROUP_ORDER.indexOf(left) - GROUP_ORDER.indexOf(right))
    .map(([id, groupedTools]) => ({
      id,
      label: toolGroupLabel(id),
      tools: groupedTools,
    }));
}

export function toolActionLabel(tool: ToolItem): string {
  if (tool.surface === "embedded") {
    return "打开工具";
  }
  if (tool.surface === "external") {
    return "在浏览器打开";
  }
  if (tool.surface === "native") {
    return "复制命令";
  }
  return "查看说明";
}

export function toolStatusText(tool: ToolItem): string {
  if (!tool.available) {
    return toolSurfaceLabel(tool.surface || "planned");
  }
  if (tool.surface === "external") {
    return "浏览器";
  }
  if (tool.surface === "native") {
    return "本地链路";
  }
  return "就绪";
}

export function toolTone(tool: ToolItem): "preview" | "authoring" | "runtime" {
  if (tool.group === "authoring") {
    return "authoring";
  }
  if (tool.group === "runtime") {
    return "runtime";
  }
  return "preview";
}
