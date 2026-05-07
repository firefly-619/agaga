import { describe, expect, it } from "vitest";

import type { ToolItem } from "./api";
import { groupTools, sortTools, toolActionLabel, toolStatusText } from "./toolPresentation";

const MOCK_TOOLS: ToolItem[] = [
  {
    tool_id: "local_sim",
    title: "Local Simulation",
    description: "Command line route",
    kind: "native_command",
    group: "runtime",
    surface: "native",
    sort_order: 50,
    availability_reason: "Copies the command",
    command: ["python", "-m", "app.cli.local_graph_sim"],
    available: true,
  },
  {
    tool_id: "ui_preview",
    title: "UI Preview",
    description: "Embedded preview",
    kind: "embedded_url",
    group: "preview",
    surface: "embedded",
    sort_order: 10,
    url: "http://127.0.0.1/ui-preview",
    available: true,
  },
  {
    tool_id: "collage_preview",
    title: "Collage Preview",
    description: "Planned route",
    kind: "native_hint",
    group: "preview",
    surface: "planned",
    sort_order: 30,
    availability_reason: "Not yet wired in",
    available: false,
  },
];

describe("toolPresentation", () => {
  it("sorts tools by explicit order before title", () => {
    expect(sortTools(MOCK_TOOLS).map((tool) => tool.tool_id)).toEqual([
      "ui_preview",
      "collage_preview",
      "local_sim",
    ]);
  });

  it("groups tools by presentation bucket", () => {
    const groups = groupTools(MOCK_TOOLS);
    expect(groups.map((group) => group.id)).toEqual(["preview", "runtime"]);
    expect(groups[0].tools.map((tool) => tool.tool_id)).toEqual(["ui_preview", "collage_preview"]);
  });

  it("derives action labels and status text from surface", () => {
    expect(toolActionLabel(MOCK_TOOLS[0])).toBe("复制命令");
    expect(toolActionLabel(MOCK_TOOLS[1])).toBe("打开工具");
    expect(toolStatusText(MOCK_TOOLS[2])).toBe("规划中");
  });
});
