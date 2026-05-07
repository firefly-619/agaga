import * as electronRenderer from "electron/renderer";

const { contextBridge, ipcRenderer } = electronRenderer;

const electronShell = {
  openExternal: (targetUrl: string) => ipcRenderer.invoke("shell:openExternal", targetUrl),
  revealPath: (targetPath: string) => ipcRenderer.invoke("shell:revealPath", targetPath),
  copyText: (value: string) => ipcRenderer.invoke("shell:copyText", value),
  getServiceInfo: () => ipcRenderer.invoke("shell:getServiceInfo"),
};

contextBridge.exposeInMainWorld("electronShell", electronShell);
