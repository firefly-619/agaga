import * as electronMain from "electron/main";
import * as electronCommon from "electron/common";
import type { BrowserWindow as ElectronBrowserWindow } from "electron";
import { spawn, type ChildProcess } from "node:child_process";
import fs from "node:fs";
import fsp from "node:fs/promises";
import os from "node:os";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const { app, BrowserWindow, dialog, ipcMain } = electronMain;
const { clipboard, shell } = electronCommon;
const MODULE_DIR = path.dirname(fileURLToPath(import.meta.url));

type ServiceReadyPayload = {
  ok: boolean;
  workspace_root: string;
  host: string;
  port: number;
  url: string;
  pid: number;
};

const DEV_SERVER_URL = (process.env.VITE_DEV_SERVER_URL ?? "").trim();
let mainWindow: ElectronBrowserWindow | null = null;
let serviceProcess: ChildProcess | null = null;
let serviceReadyFilePath = "";
let serviceInfo: ServiceReadyPayload | null = null;

const singleInstanceLock = app.requestSingleInstanceLock();
if (!singleInstanceLock) {
  app.quit();
}

function fileExists(filePath: string): boolean {
  try {
    return fs.existsSync(filePath);
  } catch {
    return false;
  }
}

function findWorkspaceRoot(): string {
  const candidates = [
    (process.env.MWW_WORKSPACE_ROOT ?? "").trim(),
    process.cwd(),
    path.resolve(process.cwd(), ".."),
    path.resolve(process.cwd(), "..", ".."),
    path.resolve(MODULE_DIR, "..", "..", "..", ".."),
    path.resolve(MODULE_DIR, "..", "..", ".."),
  ].filter(Boolean);

  for (const candidate of candidates) {
    if (fileExists(path.join(candidate, "app")) && fileExists(path.join(candidate, "README.md"))) {
      return path.resolve(candidate);
    }
  }
  throw new Error("Unable to resolve workspace root for Electron shell.");
}

function getPythonExecutable(): string {
  return (
    (process.env.MWW_PYTHON_EXECUTABLE ?? "").trim() ||
    (process.env.PYTHON ?? "").trim() ||
    "python"
  );
}

async function waitForReadyFile(
  readyFilePath: string,
  child: ChildProcess,
  timeoutMs = 30000,
): Promise<ServiceReadyPayload> {
  const startedAt = Date.now();

  while (Date.now() - startedAt < timeoutMs) {
    if (fileExists(readyFilePath)) {
      const raw = await fsp.readFile(readyFilePath, "utf-8");
      const parsed = JSON.parse(raw) as ServiceReadyPayload;
      if (parsed?.url) {
        return parsed;
      }
    }

    if (child.exitCode !== null) {
      throw new Error(`Electron shell service exited early with code ${child.exitCode}.`);
    }

    await new Promise((resolve) => setTimeout(resolve, 250));
  }

  throw new Error(`Timed out waiting for Electron shell service ready file: ${readyFilePath}`);
}

async function startPythonService(): Promise<ServiceReadyPayload> {
  if (serviceInfo) {
    return serviceInfo;
  }

  const workspaceRoot = findWorkspaceRoot();
  const readyFileName = `mww-electron-shell-${process.pid}-${Date.now()}.json`;
  serviceReadyFilePath = path.join(os.tmpdir(), readyFileName);

  const command = getPythonExecutable();
  const args = [
    "-X",
    "utf8",
    "-m",
    "app.cli.run_electron_service",
    "--root",
    workspaceRoot,
    "--ready-file",
    serviceReadyFilePath,
  ];

  const child = spawn(command, args, {
    cwd: workspaceRoot,
    stdio: ["ignore", "pipe", "pipe"],
    windowsHide: true,
  });
  serviceProcess = child;

  child.stdout?.on("data", (chunk) => {
    const message = String(chunk ?? "").trim();
    if (message) {
      console.log(`[electron-shell-service] ${message}`);
    }
  });
  child.stderr?.on("data", (chunk) => {
    const message = String(chunk ?? "").trim();
    if (message) {
      console.error(`[electron-shell-service] ${message}`);
    }
  });

  serviceInfo = await waitForReadyFile(serviceReadyFilePath, child);
  return serviceInfo;
}

async function stopPythonService(): Promise<void> {
  const child = serviceProcess;
  serviceProcess = null;
  serviceInfo = null;

  if (child && child.exitCode === null) {
    if (process.platform === "win32") {
      spawn("taskkill", ["/pid", String(child.pid), "/t", "/f"], {
        windowsHide: true,
        stdio: "ignore",
      });
    } else {
      child.kill("SIGTERM");
    }
  }

  if (serviceReadyFilePath && fileExists(serviceReadyFilePath)) {
    await fsp.rm(serviceReadyFilePath, { force: true });
  }
  serviceReadyFilePath = "";
}

function buildRendererUrl(serviceUrl: string): string {
  const query = new URLSearchParams({ serviceUrl }).toString();
  if (DEV_SERVER_URL) {
    return `${DEV_SERVER_URL}/?${query}`;
  }

  const indexHtml = path.resolve(MODULE_DIR, "../../dist/renderer/index.html");
  return `${pathToFileURL(indexHtml).toString()}?${query}`;
}

function registerIpcHandlers(): void {
  ipcMain.handle("shell:openExternal", async (_event, targetUrl: string) => {
    if (!targetUrl) {
      return false;
    }
    await shell.openExternal(targetUrl);
    return true;
  });

  ipcMain.handle("shell:revealPath", async (_event, targetPath: string) => {
    if (!targetPath) {
      return false;
    }
    shell.showItemInFolder(targetPath);
    return true;
  });

  ipcMain.handle("shell:copyText", async (_event, value: string) => {
    clipboard.writeText(String(value ?? ""));
    return true;
  });

  ipcMain.handle("shell:getServiceInfo", async () => serviceInfo);
}

async function createMainWindow(): Promise<void> {
  const ready = await startPythonService();
  const preloadPath = path.resolve(MODULE_DIR, "../preload/preload.js");

  const browserWindow = new BrowserWindow({
    width: 1680,
    height: 1040,
    minWidth: 1320,
    minHeight: 840,
    title: "千星奇域工坊",
    backgroundColor: "#0b1120",
    autoHideMenuBar: true,
    webPreferences: {
      preload: preloadPath,
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false,
    },
  });

  browserWindow.on("closed", () => {
    if (mainWindow === browserWindow) {
      mainWindow = null;
    }
  });

  mainWindow = browserWindow;
  browserWindow.once("ready-to-show", () => {
    browserWindow.show();
    browserWindow.focus();
  });
  await browserWindow.loadURL(buildRendererUrl(ready.url));

  if (DEV_SERVER_URL) {
    browserWindow.webContents.openDevTools({ mode: "detach" });
  }
}

async function bootstrap(): Promise<void> {
  try {
    registerIpcHandlers();
    await createMainWindow();
  } catch (error) {
    const message = error instanceof Error ? error.stack || error.message : String(error);
    console.error(message);
    dialog.showErrorBox("千星奇域工坊 · Electron 壳体启动失败", message);
    await stopPythonService();
    app.quit();
  }
}

app.whenReady().then(bootstrap);

app.on("second-instance", () => {
  const target = mainWindow;
  if (!target) {
    return;
  }
  if (target.isMinimized()) {
    target.restore();
  }
  target.show();
  target.focus();
});

app.on("activate", () => {
  if (BrowserWindow.getAllWindows().length === 0) {
    void createMainWindow();
  }
});

app.on("before-quit", () => {
  void stopPythonService();
});

app.on("window-all-closed", () => {
  if (process.platform !== "darwin") {
    app.quit();
  }
});
