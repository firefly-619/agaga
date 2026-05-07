import { createWriteStream, existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, isAbsolute, join, relative, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { pipeline } from "node:stream/promises";

const SERVER_NAME = "ayaya-stitch-ui";
const SERVER_VERSION = "0.1.0";
const DEFAULT_PROTOCOL_VERSION = "2024-11-05";

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);
const PROJECT_ROOT = resolve(__dirname, "../..");
const WORKSPACE_ROOT = resolve(
  process.env.AYAYA_STITCH_WORKSPACE_ROOT || resolve(PROJECT_ROOT, ".."),
);
const OUTPUT_ROOT = resolveInsideWorkspace(
  process.env.AYAYA_STITCH_OUTPUT_ROOT || "outputs/stitch_ui_mcp",
);

const DEVICE_TYPES = new Set(["MOBILE", "DESKTOP", "TABLET", "AGNOSTIC"]);
const MODEL_IDS = new Set(["GEMINI_3_PRO", "GEMINI_3_FLASH"]);
const CREATIVE_RANGES = new Set(["REFINE", "EXPLORE", "REIMAGINE"]);
const VARIANT_ASPECTS = new Set([
  "LAYOUT",
  "COLOR_SCHEME",
  "IMAGES",
  "TEXT_FONT",
  "TEXT_CONTENT",
]);

class ToolError extends Error {
  constructor(message) {
    super(message);
    this.name = "ToolError";
  }
}

function isInside(child, root) {
  const rel = relative(root, child);
  return rel === "" || (!rel.startsWith("..") && !isAbsolute(rel));
}

function resolveInsideWorkspace(inputPath = ".") {
  const raw = String(inputPath || ".");
  const candidate = isAbsolute(raw) ? resolve(raw) : resolve(WORKSPACE_ROOT, raw);
  if (!isInside(candidate, WORKSPACE_ROOT)) {
    throw new ToolError(`path escapes workspace root: ${raw}`);
  }
  return candidate;
}

function workspaceRel(absPath) {
  const resolved = resolve(absPath);
  if (!isInside(resolved, WORKSPACE_ROOT)) {
    return resolved;
  }
  const relPath = relative(WORKSPACE_ROOT, resolved).replaceAll("\\", "/");
  return relPath || ".";
}

function clampInt(value, fallback, min, max) {
  const parsed = Number.parseInt(String(value ?? ""), 10);
  if (Number.isNaN(parsed)) {
    return fallback;
  }
  return Math.max(min, Math.min(max, parsed));
}

function asBool(value, fallback = false) {
  if (value === undefined || value === null) {
    return fallback;
  }
  if (typeof value === "boolean") {
    return value;
  }
  return ["1", "true", "yes", "on"].includes(String(value).trim().toLowerCase());
}

function asArray(value) {
  if (value === undefined || value === null) {
    return [];
  }
  return Array.isArray(value) ? value : [value];
}

function sanitizeSegment(value, fallback = "item") {
  const clean = String(value || fallback)
    .replace(/[^a-zA-Z0-9._-]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 80);
  return clean || fallback;
}

function timestampId() {
  return new Date().toISOString().replace(/[:.]/g, "-");
}

function getAuthStatus() {
  const hasApiKey = Boolean(process.env.STITCH_API_KEY);
  const hasAccessToken = Boolean(process.env.STITCH_ACCESS_TOKEN);
  const hasCloudProject = Boolean(process.env.GOOGLE_CLOUD_PROJECT);
  const oauthReady = hasAccessToken && hasCloudProject;
  return {
    hasApiKey,
    hasAccessToken,
    hasCloudProject,
    ready: hasApiKey || oauthReady,
    mode: hasApiKey ? "api_key" : oauthReady ? "oauth" : "missing",
  };
}

function sdkClientOptions(args = {}) {
  const options = {};
  if (process.env.STITCH_API_KEY) {
    options.apiKey = process.env.STITCH_API_KEY;
  }
  if (process.env.STITCH_ACCESS_TOKEN) {
    options.accessToken = process.env.STITCH_ACCESS_TOKEN;
  }
  if (process.env.GOOGLE_CLOUD_PROJECT) {
    options.projectId = process.env.GOOGLE_CLOUD_PROJECT;
  }
  const baseUrl = args.baseUrl || process.env.STITCH_HOST;
  if (baseUrl) {
    options.baseUrl = String(baseUrl);
  }
  options.timeout = clampInt(args.timeoutMs, 300_000, 5_000, 900_000);
  return options;
}

function redactedClientOptions(args = {}) {
  const options = sdkClientOptions(args);
  return {
    hasApiKey: Boolean(options.apiKey),
    hasAccessToken: Boolean(options.accessToken),
    hasProjectId: Boolean(options.projectId),
    baseUrl: options.baseUrl || "default",
    timeout: options.timeout,
  };
}

async function loadStitchSdk() {
  try {
    return await import("@google/stitch-sdk");
  } catch (error) {
    const message = error?.code === "ERR_MODULE_NOT_FOUND"
      ? "未安装 @google/stitch-sdk。请在 tools/stitch_ui_mcp 下运行 npm install。"
      : `无法加载 @google/stitch-sdk: ${error?.message || error}`;
    throw new ToolError(message);
  }
}

async function withStitchClient(args, callback) {
  const sdk = await loadStitchSdk();
  const { Stitch, StitchToolClient } = sdk;
  if (!Stitch || !StitchToolClient) {
    throw new ToolError("@google/stitch-sdk 缺少 Stitch 或 StitchToolClient 导出。");
  }
  const client = new StitchToolClient(sdkClientOptions(args));
  const stitch = new Stitch(client);
  try {
    return await callback({ stitch, client, sdk });
  } finally {
    if (typeof client.close === "function") {
      await client.close();
    }
  }
}

function validateDeviceType(value, fallback = "DESKTOP") {
  const deviceType = String(value || fallback).toUpperCase();
  if (!DEVICE_TYPES.has(deviceType)) {
    throw new ToolError(`deviceType must be one of: ${Array.from(DEVICE_TYPES).join(", ")}`);
  }
  return deviceType;
}

function validateModelId(value) {
  if (!value) {
    return undefined;
  }
  const modelId = String(value).toUpperCase();
  if (!MODEL_IDS.has(modelId)) {
    throw new ToolError(`modelId must be one of: ${Array.from(MODEL_IDS).join(", ")}`);
  }
  return modelId;
}

function screenSummary(screen, extra = {}) {
  return {
    projectId: screen.projectId,
    screenId: screen.screenId || screen.id,
    id: screen.id || screen.screenId,
    ...extra,
  };
}

async function urlsForScreen(screen, includeHtml = true, includeImage = true) {
  const result = {};
  if (includeHtml) {
    result.htmlUrl = await screen.getHtml();
  }
  if (includeImage) {
    result.imageUrl = await screen.getImage();
  }
  return result;
}

function readSnippet(fileSpec, fallbackMaxLines = 120) {
  const spec = typeof fileSpec === "string" ? { path: fileSpec } : fileSpec || {};
  if (!spec.path) {
    throw new ToolError("currentFiles item must include a path");
  }
  const absPath = resolveInsideWorkspace(spec.path);
  if (!existsSync(absPath)) {
    throw new ToolError(`file does not exist: ${spec.path}`);
  }
  const startLine = clampInt(spec.startLine, 1, 1, 1_000_000);
  const maxLines = clampInt(spec.maxLines, fallbackMaxLines, 1, 300);
  const maxChars = clampInt(spec.maxChars, 40_000, 1_000, 120_000);
  const text = readFileSync(absPath, "utf8").slice(0, maxChars);
  const lines = text.split(/\r?\n/);
  const selected = lines.slice(startLine - 1, startLine - 1 + maxLines);
  return {
    path: workspaceRel(absPath),
    startLine,
    maxLines,
    text: selected.join("\n"),
    truncated: startLine - 1 + maxLines < lines.length,
  };
}

function buildAyayaPrompt(args = {}) {
  const task = String(args.task || "").trim();
  if (!task) {
    throw new ToolError("task is required");
  }
  const targetSurface = String(args.targetSurface || "electron_shell");
  const route = String(args.route || "").trim();
  const styleDirection = String(args.styleDirection || "").trim();
  const constraints = asArray(args.constraints).map((item) => String(item).trim()).filter(Boolean);
  const snippets = asArray(args.currentFiles).slice(0, 8).map((spec) => readSnippet(spec));
  const deviceType = validateDeviceType(args.deviceType, "DESKTOP");

  const lines = [
    "Design or revise an Ayaya / Miliastra Wonderland Workshop UI screen.",
    "",
    "Project context:",
    "- Ayaya is a Windows desktop workshop for graph/resource/tool workflows.",
    "- Python remains the business source of truth.",
    "- Electron is the shell for high-frequency routes such as /tools and /workspace.",
    "- PyQt companion behavior still exists; do not assume everything is a web rewrite.",
    "- The generated design should be practical for implementation in React + TypeScript under tools/electron_shell.",
    "",
    "UI task:",
    task,
    "",
    `Target surface: ${targetSurface}`,
    route ? `Target route: ${route}` : "Target route: not specified",
    `Device type: ${deviceType}`,
  ];

  if (styleDirection) {
    lines.push(`Style direction: ${styleDirection}`);
  }

  lines.push(
    "",
    "Design requirements:",
    "- Build the actual app/work surface, not a marketing landing page.",
    "- Prefer dense but readable operational UI: clear navigation, status, tools, panels, and repeated workflows.",
    "- Use restrained visual styling suitable for repeated desktop use.",
    "- Keep text short enough for compact controls and sidebars.",
    "- Make the result easy to translate into React components, state panels, toolbar buttons, and route-level layouts.",
  );

  if (constraints.length > 0) {
    lines.push("", "Additional constraints:");
    for (const constraint of constraints) {
      lines.push(`- ${constraint}`);
    }
  }

  if (snippets.length > 0) {
    lines.push("", "Current local code snippets for context:");
    for (const snippet of snippets) {
      lines.push(
        "",
        `File: ${snippet.path} starting line ${snippet.startLine}`,
        "```",
        snippet.text,
        "```",
      );
    }
  }

  lines.push(
    "",
    "Return a coherent screen design with realistic labels and structure. Favor a design that Codex can implement in the existing Electron shell without changing Python business logic.",
  );

  return {
    prompt: lines.join("\n"),
    deviceType,
    targetSurface,
    route,
    includedFiles: snippets.map((snippet) => ({
      path: snippet.path,
      startLine: snippet.startLine,
      maxLines: snippet.maxLines,
      truncated: snippet.truncated,
    })),
  };
}

function ensureOutputDir(...segments) {
  const target = resolve(OUTPUT_ROOT, ...segments.map((segment) => sanitizeSegment(segment)));
  if (!isInside(target, OUTPUT_ROOT) || !isInside(target, WORKSPACE_ROOT)) {
    throw new ToolError("output path escapes configured Stitch output root");
  }
  mkdirSync(target, { recursive: true });
  return target;
}

async function downloadUrl(url, outputPath) {
  const response = await fetch(url);
  if (!response.ok || !response.body) {
    throw new ToolError(`download failed ${response.status}: ${url}`);
  }
  await pipeline(response.body, createWriteStream(outputPath));
  return outputPath;
}

async function toolStitchHandshake(args = {}) {
  const probeRemote = asBool(args.probeRemote, false);
  const auth = getAuthStatus();
  const result = {
    server: { name: SERVER_NAME, version: SERVER_VERSION },
    node: process.version,
    workspaceRoot: WORKSPACE_ROOT,
    projectRoot: PROJECT_ROOT,
    outputRoot: OUTPUT_ROOT,
    auth,
    clientOptions: redactedClientOptions(args),
    sdk: { installed: false },
    remote: { probed: false },
    nextSteps: [],
  };

  let sdk;
  try {
    sdk = await loadStitchSdk();
    result.sdk = {
      installed: true,
      exports: ["Stitch", "StitchToolClient", "stitch", "toolMap"].filter((key) => Boolean(sdk[key])),
    };
  } catch (error) {
    result.sdk = { installed: false, error: error.message };
    result.nextSteps.push("在 tools/stitch_ui_mcp 目录运行 npm install。");
    return result;
  }

  if (!auth.ready) {
    result.nextSteps.push("配置 STITCH_API_KEY，或配置 STITCH_ACCESS_TOKEN + GOOGLE_CLOUD_PROJECT。");
    return result;
  }

  if (!probeRemote) {
    result.nextSteps.push("如需验证远端 Stitch MCP，把 probeRemote 设为 true。");
    return result;
  }

  await withStitchClient(args, async ({ client }) => {
    result.remote.probed = true;
    const listed = await client.listTools();
    result.remote.toolCount = Array.isArray(listed?.tools) ? listed.tools.length : 0;
    result.remote.tools = (listed?.tools || []).map((tool) => ({
      name: tool.name,
      description: tool.description,
    }));
  });
  return result;
}

function toolMakeUiGenerationPrompt(args = {}) {
  return buildAyayaPrompt(args);
}

async function toolStitchCreateProject(args = {}) {
  const title = String(args.title || "").trim();
  if (!title) {
    throw new ToolError("title is required");
  }
  return await withStitchClient(args, async ({ stitch }) => {
    const project = await stitch.createProject(title);
    return {
      title,
      projectId: project.projectId || project.id,
      id: project.id || project.projectId,
    };
  });
}

async function toolStitchListProjects(args = {}) {
  return await withStitchClient(args, async ({ stitch }) => {
    const projects = await stitch.projects();
    return {
      count: projects.length,
      projects: projects.map((project) => ({
        projectId: project.projectId || project.id,
        id: project.id || project.projectId,
      })),
    };
  });
}

async function toolStitchGenerateScreen(args = {}) {
  let projectId = String(args.projectId || "").trim();
  const prompt = args.prompt || (args.task ? buildAyayaPrompt(args).prompt : "");
  if (!String(prompt).trim()) {
    throw new ToolError("prompt or task is required");
  }
  const deviceType = validateDeviceType(args.deviceType, "DESKTOP");
  const includeHtml = asBool(args.includeHtmlUrl, true);
  const includeImage = asBool(args.includeImageUrl, true);
  return await withStitchClient(args, async ({ stitch }) => {
    let project;
    if (projectId) {
      project = stitch.project(projectId);
    } else {
      const title = String(args.title || "Ayaya UI Experiment").trim();
      project = await stitch.createProject(title);
      projectId = project.projectId || project.id;
    }
    const screen = await project.generate(String(prompt), deviceType);
    const urls = await urlsForScreen(screen, includeHtml, includeImage);
    return {
      projectId,
      ...screenSummary(screen),
      deviceType,
      ...urls,
    };
  });
}

async function toolStitchEditScreen(args = {}) {
  const projectId = String(args.projectId || "").trim();
  const screenId = String(args.screenId || "").trim();
  const prompt = String(args.prompt || "").trim();
  if (!projectId || !screenId || !prompt) {
    throw new ToolError("projectId, screenId, and prompt are required");
  }
  const deviceType = validateDeviceType(args.deviceType, "DESKTOP");
  const modelId = validateModelId(args.modelId);
  return await withStitchClient(args, async ({ stitch }) => {
    const project = stitch.project(projectId);
    const screen = await project.getScreen(screenId);
    const edited = await screen.edit(prompt, deviceType, modelId);
    const urls = await urlsForScreen(
      edited,
      asBool(args.includeHtmlUrl, true),
      asBool(args.includeImageUrl, true),
    );
    return {
      source: { projectId, screenId },
      ...screenSummary(edited),
      deviceType,
      modelId,
      ...urls,
    };
  });
}

async function toolStitchGenerateVariants(args = {}) {
  const projectId = String(args.projectId || "").trim();
  const screenId = String(args.screenId || "").trim();
  const prompt = String(args.prompt || "").trim();
  if (!projectId || !screenId || !prompt) {
    throw new ToolError("projectId, screenId, and prompt are required");
  }
  const deviceType = validateDeviceType(args.deviceType, "DESKTOP");
  const modelId = validateModelId(args.modelId);
  const variantCount = clampInt(args.variantCount, 3, 1, 5);
  const creativeRange = String(args.creativeRange || "EXPLORE").toUpperCase();
  if (!CREATIVE_RANGES.has(creativeRange)) {
    throw new ToolError(`creativeRange must be one of: ${Array.from(CREATIVE_RANGES).join(", ")}`);
  }
  const aspects = asArray(args.aspects)
    .map((aspect) => String(aspect).toUpperCase())
    .filter((aspect) => VARIANT_ASPECTS.has(aspect));
  const variantOptions = {
    variantCount,
    creativeRange,
    ...(aspects.length > 0 ? { aspects } : {}),
  };
  return await withStitchClient(args, async ({ stitch }) => {
    const project = stitch.project(projectId);
    const screen = await project.getScreen(screenId);
    const variants = await screen.variants(prompt, variantOptions, deviceType, modelId);
    const includeUrls = asBool(args.includeUrls, true);
    const summaries = [];
    for (const variant of variants) {
      summaries.push({
        ...screenSummary(variant),
        ...(includeUrls ? await urlsForScreen(variant, true, true) : {}),
      });
    }
    return {
      source: { projectId, screenId },
      deviceType,
      modelId,
      variantOptions,
      count: summaries.length,
      variants: summaries,
    };
  });
}

async function toolStitchSaveScreenAssets(args = {}) {
  const projectId = String(args.projectId || "").trim();
  const screenId = String(args.screenId || "").trim();
  const saveHtml = asBool(args.saveHtml, true);
  const saveImage = asBool(args.saveImage, true);
  let htmlUrl = String(args.htmlUrl || "").trim();
  let imageUrl = String(args.imageUrl || "").trim();
  if ((!htmlUrl && saveHtml) || (!imageUrl && saveImage)) {
    if (!projectId || !screenId) {
      throw new ToolError("projectId and screenId are required when htmlUrl/imageUrl are not provided");
    }
    await withStitchClient(args, async ({ stitch }) => {
      const screen = await stitch.project(projectId).getScreen(screenId);
      if (!htmlUrl && saveHtml) {
        htmlUrl = await screen.getHtml();
      }
      if (!imageUrl && saveImage) {
        imageUrl = await screen.getImage();
      }
    });
  }

  const dir = ensureOutputDir(projectId || "external", screenId || timestampId());
  const saved = {};
  if (saveHtml && htmlUrl) {
    saved.html = workspaceRel(await downloadUrl(htmlUrl, join(dir, "screen.html")));
  }
  if (saveImage && imageUrl) {
    const ext = imageUrl.toLowerCase().includes(".jpg") || imageUrl.toLowerCase().includes(".jpeg") ? "jpg" : "png";
    saved.image = workspaceRel(await downloadUrl(imageUrl, join(dir, `screen.${ext}`)));
  }
  return {
    projectId,
    screenId,
    outputDir: workspaceRel(dir),
    htmlUrl: htmlUrl || undefined,
    imageUrl: imageUrl || undefined,
    saved,
  };
}

function toolCreateUiPatchHandoff(args = {}) {
  const changeGoal = String(args.changeGoal || args.task || "").trim();
  if (!changeGoal) {
    throw new ToolError("changeGoal or task is required");
  }
  const targetFiles = asArray(args.targetFiles).map((item) => workspaceRel(resolveInsideWorkspace(item)));
  const localAssets = asArray(args.localAssets).map((item) => workspaceRel(resolveInsideWorkspace(item)));
  const handoff = {
    createdAt: new Date().toISOString(),
    changeGoal,
    targetSurface: args.targetSurface || "electron_shell",
    route: args.route || "",
    stitch: {
      projectId: args.projectId || "",
      screenId: args.screenId || "",
      htmlUrl: args.htmlUrl || "",
      imageUrl: args.imageUrl || "",
    },
    localAssets,
    targetFiles,
    implementationGuidance: [
      "Treat Stitch output as design input, not production source of truth.",
      "Implement in tools/electron_shell using existing React/TypeScript patterns.",
      "Keep Python business behavior unchanged.",
      "Preserve Ayaya architecture boundaries; do not move PyQt companion behavior unless the task explicitly asks for it.",
      "Run the relevant Electron build/typecheck/test after implementation.",
    ],
    notes: asArray(args.notes).map((item) => String(item)),
  };
  const dir = ensureOutputDir("handoffs");
  const baseName = `${timestampId()}-${sanitizeSegment(args.route || args.projectId || "ui")}`;
  const jsonPath = join(dir, `${baseName}.json`);
  const mdPath = join(dir, `${baseName}.md`);
  const markdown = [
    "# Stitch UI Handoff",
    "",
    `- Change goal: ${handoff.changeGoal}`,
    `- Target surface: ${handoff.targetSurface}`,
    `- Route: ${handoff.route || "(not specified)"}`,
    `- Stitch project: ${handoff.stitch.projectId || "(not specified)"}`,
    `- Stitch screen: ${handoff.stitch.screenId || "(not specified)"}`,
    `- HTML URL: ${handoff.stitch.htmlUrl || "(not provided)"}`,
    `- Image URL: ${handoff.stitch.imageUrl || "(not provided)"}`,
    "",
    "## Local Assets",
    ...(localAssets.length ? localAssets.map((item) => `- ${item}`) : ["- (none)"]),
    "",
    "## Target Files",
    ...(targetFiles.length ? targetFiles.map((item) => `- ${item}`) : ["- (not specified)"]),
    "",
    "## Implementation Guidance",
    ...handoff.implementationGuidance.map((item) => `- ${item}`),
    "",
  ].join("\n");
  writeFileSync(jsonPath, JSON.stringify(handoff, null, 2), "utf8");
  writeFileSync(mdPath, markdown, "utf8");
  return {
    handoff: workspaceRel(jsonPath),
    markdown: workspaceRel(mdPath),
    summary: handoff,
  };
}

async function toolStitchCallTool(args = {}) {
  const toolName = String(args.toolName || "").trim();
  if (!toolName) {
    throw new ToolError("toolName is required");
  }
  const toolArgs = args.arguments && typeof args.arguments === "object" ? args.arguments : {};
  return await withStitchClient(args, async ({ client }) => {
    return await client.callTool(toolName, toolArgs);
  });
}

const TOOLS = {
  stitch_handshake: {
    description: "诊断本地 MCP、Stitch SDK、认证环境和可选远端 Stitch MCP 工具状态。",
    inputSchema: {
      type: "object",
      properties: {
        probeRemote: { type: "boolean", default: false },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer", default: 300000 },
      },
      additionalProperties: false,
    },
    handler: toolStitchHandshake,
  },
  make_ui_generation_prompt: {
    description: "把 Ayaya UI 需求和当前文件片段整理成适合 Stitch 生成或编辑的 prompt。",
    inputSchema: {
      type: "object",
      required: ["task"],
      properties: {
        task: { type: "string" },
        targetSurface: { type: "string", default: "electron_shell" },
        route: { type: "string" },
        styleDirection: { type: "string" },
        deviceType: { type: "string", enum: Array.from(DEVICE_TYPES), default: "DESKTOP" },
        constraints: { type: "array", items: { type: "string" } },
        currentFiles: {
          type: "array",
          items: {
            oneOf: [
              { type: "string" },
              {
                type: "object",
                properties: {
                  path: { type: "string" },
                  startLine: { type: "integer" },
                  maxLines: { type: "integer" },
                  maxChars: { type: "integer" },
                },
              },
            ],
          },
        },
      },
      additionalProperties: false,
    },
    handler: toolMakeUiGenerationPrompt,
  },
  stitch_create_project: {
    description: "调用 Stitch 创建项目，返回 projectId。",
    inputSchema: {
      type: "object",
      required: ["title"],
      properties: {
        title: { type: "string" },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: false,
    },
    handler: toolStitchCreateProject,
  },
  stitch_list_projects: {
    description: "列出当前凭据可访问的 Stitch 项目。",
    inputSchema: {
      type: "object",
      properties: {
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: false,
    },
    handler: toolStitchListProjects,
  },
  stitch_generate_screen: {
    description: "用 Stitch 在指定或新建项目中生成 UI screen。",
    inputSchema: {
      type: "object",
      properties: {
        projectId: { type: "string" },
        title: { type: "string" },
        prompt: { type: "string" },
        task: { type: "string" },
        route: { type: "string" },
        targetSurface: { type: "string" },
        deviceType: { type: "string", enum: Array.from(DEVICE_TYPES), default: "DESKTOP" },
        includeHtmlUrl: { type: "boolean", default: true },
        includeImageUrl: { type: "boolean", default: true },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: true,
    },
    handler: toolStitchGenerateScreen,
  },
  stitch_edit_screen: {
    description: "用 Stitch prompt 修改已有 screen。",
    inputSchema: {
      type: "object",
      required: ["projectId", "screenId", "prompt"],
      properties: {
        projectId: { type: "string" },
        screenId: { type: "string" },
        prompt: { type: "string" },
        deviceType: { type: "string", enum: Array.from(DEVICE_TYPES), default: "DESKTOP" },
        modelId: { type: "string", enum: Array.from(MODEL_IDS) },
        includeHtmlUrl: { type: "boolean", default: true },
        includeImageUrl: { type: "boolean", default: true },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: false,
    },
    handler: toolStitchEditScreen,
  },
  stitch_generate_variants: {
    description: "基于已有 Stitch screen 生成多个 UI 设计变体。",
    inputSchema: {
      type: "object",
      required: ["projectId", "screenId", "prompt"],
      properties: {
        projectId: { type: "string" },
        screenId: { type: "string" },
        prompt: { type: "string" },
        variantCount: { type: "integer", minimum: 1, maximum: 5, default: 3 },
        creativeRange: { type: "string", enum: Array.from(CREATIVE_RANGES), default: "EXPLORE" },
        aspects: { type: "array", items: { type: "string", enum: Array.from(VARIANT_ASPECTS) } },
        deviceType: { type: "string", enum: Array.from(DEVICE_TYPES), default: "DESKTOP" },
        modelId: { type: "string", enum: Array.from(MODEL_IDS) },
        includeUrls: { type: "boolean", default: true },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: false,
    },
    handler: toolStitchGenerateVariants,
  },
  stitch_save_screen_assets: {
    description: "把 Stitch HTML / 截图 URL 下载到 outputs/stitch_ui_mcp。",
    inputSchema: {
      type: "object",
      properties: {
        projectId: { type: "string" },
        screenId: { type: "string" },
        htmlUrl: { type: "string" },
        imageUrl: { type: "string" },
        saveHtml: { type: "boolean", default: true },
        saveImage: { type: "boolean", default: true },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: false,
    },
    handler: toolStitchSaveScreenAssets,
  },
  create_ui_patch_handoff: {
    description: "生成本地 handoff 文件，指导 Codex 把 Stitch 设计落实到 Electron UI。",
    inputSchema: {
      type: "object",
      required: ["changeGoal"],
      properties: {
        changeGoal: { type: "string" },
        task: { type: "string" },
        targetSurface: { type: "string", default: "electron_shell" },
        route: { type: "string" },
        projectId: { type: "string" },
        screenId: { type: "string" },
        htmlUrl: { type: "string" },
        imageUrl: { type: "string" },
        localAssets: { type: "array", items: { type: "string" } },
        targetFiles: { type: "array", items: { type: "string" } },
        notes: { type: "array", items: { type: "string" } },
      },
      additionalProperties: false,
    },
    handler: toolCreateUiPatchHandoff,
  },
  stitch_call_tool: {
    description: "高级用法：直接调用 Stitch MCP 远端工具。",
    inputSchema: {
      type: "object",
      required: ["toolName"],
      properties: {
        toolName: { type: "string" },
        arguments: { type: "object" },
        baseUrl: { type: "string" },
        timeoutMs: { type: "integer" },
      },
      additionalProperties: false,
    },
    handler: toolStitchCallTool,
  },
};

function toolSpecs() {
  return Object.entries(TOOLS).map(([name, tool]) => ({
    name,
    description: tool.description,
    inputSchema: tool.inputSchema,
  }));
}

function jsonText(value) {
  return JSON.stringify(value, null, 2);
}

function success(id, result) {
  return { jsonrpc: "2.0", id, result };
}

function error(id, code, message) {
  return { jsonrpc: "2.0", id, error: { code, message } };
}

export async function handleRequest(message) {
  const method = String(message?.method || "");
  const id = message?.id;
  const params = message?.params && typeof message.params === "object" ? message.params : {};

  if (method.startsWith("notifications/")) {
    return null;
  }
  if (method === "initialize") {
    return success(id, {
      protocolVersion: String(params.protocolVersion || DEFAULT_PROTOCOL_VERSION),
      capabilities: { tools: { listChanged: false } },
      serverInfo: { name: SERVER_NAME, version: SERVER_VERSION },
    });
  }
  if (method === "ping") {
    return success(id, {});
  }
  if (method === "tools/list") {
    return success(id, { tools: toolSpecs() });
  }
  if (method === "tools/call") {
    const toolName = String(params.name || "");
    const tool = TOOLS[toolName];
    const args = params.arguments && typeof params.arguments === "object" ? params.arguments : {};
    if (!tool) {
      return success(id, {
        content: [{ type: "text", text: `unknown tool: ${toolName}` }],
        isError: true,
      });
    }
    try {
      const result = await tool.handler(args);
      return success(id, { content: [{ type: "text", text: jsonText(result) }] });
    } catch (caught) {
      return success(id, {
        content: [{ type: "text", text: caught?.message || String(caught) }],
        isError: true,
      });
    }
  }
  if (method === "resources/list") {
    return success(id, { resources: [] });
  }
  if (method === "prompts/list") {
    return success(id, { prompts: [] });
  }
  return error(id, -32601, `method not found: ${method}`);
}

function parseJsonPayload(payload) {
  try {
    return JSON.parse(payload.toString("utf8"));
  } catch (caught) {
    process.stderr.write(`invalid json-rpc message: ${caught?.message || caught}\n`);
    return null;
  }
}

function parseContentLengthHeader(headerText) {
  for (const line of headerText.split(/\r?\n/)) {
    const match = /^content-length\s*:\s*(\d+)\s*$/i.exec(line.trim());
    if (match) {
      return Number.parseInt(match[1], 10);
    }
  }
  return undefined;
}

async function* readStdioMessages() {
  let buffer = Buffer.alloc(0);
  const crlfHeaderEnd = Buffer.from("\r\n\r\n");
  const lfHeaderEnd = Buffer.from("\n\n");

  for await (const chunk of process.stdin) {
    buffer = Buffer.concat([buffer, Buffer.isBuffer(chunk) ? chunk : Buffer.from(chunk)]);
    while (buffer.length > 0) {
      while (buffer.length > 0 && (buffer[0] === 0x0d || buffer[0] === 0x0a)) {
        buffer = buffer.subarray(1);
      }
      if (buffer.length === 0) {
        break;
      }

      const prefix = buffer.subarray(0, Math.min(buffer.length, 32)).toString("utf8").toLowerCase();
      if (prefix.startsWith("content-length:")) {
        let headerEnd = buffer.indexOf(crlfHeaderEnd);
        let delimiterLength = crlfHeaderEnd.length;
        if (headerEnd < 0) {
          headerEnd = buffer.indexOf(lfHeaderEnd);
          delimiterLength = lfHeaderEnd.length;
        }
        if (headerEnd < 0) {
          break;
        }
        const headerText = buffer.subarray(0, headerEnd).toString("utf8");
        const contentLength = parseContentLengthHeader(headerText);
        if (!Number.isInteger(contentLength)) {
          process.stderr.write("invalid Content-Length header\n");
          buffer = buffer.subarray(headerEnd + delimiterLength);
          continue;
        }
        const payloadStart = headerEnd + delimiterLength;
        const payloadEnd = payloadStart + contentLength;
        if (buffer.length < payloadEnd) {
          break;
        }
        const message = parseJsonPayload(buffer.subarray(payloadStart, payloadEnd));
        buffer = buffer.subarray(payloadEnd);
        if (message && typeof message === "object") {
          yield message;
        }
        continue;
      }

      const newline = buffer.indexOf(0x0a);
      if (newline < 0) {
        break;
      }
      const line = buffer.subarray(0, newline).toString("utf8").trim();
      buffer = buffer.subarray(newline + 1);
      if (!line) {
        continue;
      }
      const message = parseJsonPayload(Buffer.from(line, "utf8"));
      if (message && typeof message === "object") {
        yield message;
      }
    }
  }

  const tail = buffer.toString("utf8").trim();
  if (tail && !tail.toLowerCase().startsWith("content-length:")) {
    const message = parseJsonPayload(Buffer.from(tail, "utf8"));
    if (message && typeof message === "object") {
      yield message;
    }
  }
}

function writeMessage(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

export async function main() {
  for await (const message of readStdioMessages()) {
    const response = await handleRequest(message);
    if (response) {
      writeMessage(response);
    }
  }
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  main().catch((caught) => {
    process.stderr.write(`${caught?.stack || caught}\n`);
    process.exitCode = 1;
  });
}
