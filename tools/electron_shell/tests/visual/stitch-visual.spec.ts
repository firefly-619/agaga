import { expect, test, type Page } from "@playwright/test";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import pixelmatch from "pixelmatch";
import { PNG } from "pngjs";

import { mockElectronService } from "./mockService";

const currentDir = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(currentDir, "../../../..");
const stitchMcpRoot = path.join(repoRoot, "stitch_mcp_exports", "design_system_implementation");
const stitchLegacyRoot = path.join(repoRoot, "stitch_exports", "design_system_implementation");
const diffRoot = path.join(process.cwd(), "test-results", "stitch-visual-diffs");
const maxDiffPixelRatio = 0.005;

type VisualCase = {
  name: string;
  referenceDir: string;
  path: string;
};

function referencePath(referenceDir: string) {
  const mcpPath = path.join(stitchMcpRoot, referenceDir, "screenshot.png");
  if (fs.existsSync(mcpPath)) {
    return mcpPath;
  }
  return path.join(stitchLegacyRoot, referenceDir, "screenshot.png");
}

async function expectScreenshotToMatchStitch(page: Page, name: string, expectedPath: string) {
  const actualBuffer = await page.screenshot({
    animations: "disabled",
    caret: "hide",
    scale: "css",
  });
  let actual = PNG.sync.read(actualBuffer);
  const expected = PNG.sync.read(fs.readFileSync(expectedPath));
  if (actual.width !== expected.width || actual.height !== expected.height) {
    const resized = new PNG({ width: expected.width, height: expected.height });
    PNG.bitblt(
      resizeNearest(actual, expected.width, expected.height),
      resized,
      0,
      0,
      expected.width,
      expected.height,
      0,
      0,
    );
    actual = resized;
  }

  const diff = new PNG({ width: expected.width, height: expected.height });
  const diffPixels = pixelmatch(
    expected.data,
    actual.data,
    diff.data,
    expected.width,
    expected.height,
    { threshold: 0.1 },
  );
  const diffRatio = diffPixels / (expected.width * expected.height);
  if (diffRatio > maxDiffPixelRatio) {
    fs.mkdirSync(diffRoot, { recursive: true });
    fs.writeFileSync(path.join(diffRoot, `${name}.diff.png`), PNG.sync.write(diff));
    fs.writeFileSync(path.join(diffRoot, `${name}.actual.png`), PNG.sync.write(actual));
  }
  expect(diffRatio, `${name} pixel diff ratio`).toBeLessThanOrEqual(maxDiffPixelRatio);
}

function resizeNearest(source: PNG, targetWidth: number, targetHeight: number) {
  const target = new PNG({ width: targetWidth, height: targetHeight });
  for (let y = 0; y < targetHeight; y += 1) {
    const sourceY = Math.min(source.height - 1, Math.floor((y * source.height) / targetHeight));
    for (let x = 0; x < targetWidth; x += 1) {
      const sourceX = Math.min(source.width - 1, Math.floor((x * source.width) / targetWidth));
      const sourceIndex = (sourceY * source.width + sourceX) * 4;
      const targetIndex = (y * targetWidth + x) * 4;
      target.data[targetIndex] = source.data[sourceIndex];
      target.data[targetIndex + 1] = source.data[sourceIndex + 1];
      target.data[targetIndex + 2] = source.data[sourceIndex + 2];
      target.data[targetIndex + 3] = source.data[sourceIndex + 3];
    }
  }
  return target;
}

const connectedCases: VisualCase[] = [
  {
    name: "workshop-dashboard-tools",
    referenceDir: "workshop-dashboard-tools",
    path: "/tools",
  },
  {
    name: "service-configuration",
    referenceDir: "service-configuration",
    path: "/service",
  },
  {
    name: "blueprint-editor-workspace",
    referenceDir: "blueprint-editor-workspace",
    path: "/workspace",
  },
  {
    name: "node-inspector-detail",
    referenceDir: "node-inspector-detail",
    path: "/workspace",
  },
];

test.beforeEach(async ({ page }) => {
  await mockElectronService(page);
});

test("startup-connection matches Stitch baseline", async ({ page }) => {
  await page.goto("/");
  await page.waitForLoadState("networkidle");
  await expectScreenshotToMatchStitch(page, "startup-connection", referencePath("startup-connection"));
});

for (const visualCase of connectedCases) {
  test(`${visualCase.name} matches Stitch baseline`, async ({ page }) => {
    await page.goto(`/?serviceUrl=http://127.0.0.1:17911&route=${encodeURIComponent(visualCase.path)}`);
    await page.waitForLoadState("networkidle");
    await expectScreenshotToMatchStitch(page, visualCase.name, referencePath(visualCase.referenceDir));
  });
}
