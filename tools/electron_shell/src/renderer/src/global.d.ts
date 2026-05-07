export {};

declare global {
  interface Window {
    electronShell?: {
      openExternal: (targetUrl: string) => Promise<boolean>;
      revealPath: (targetPath: string) => Promise<boolean>;
      copyText: (value: string) => Promise<boolean>;
      getServiceInfo: () => Promise<{
        url?: string;
        workspace_root?: string;
        host?: string;
        port?: number;
      } | null>;
    };
  }
}
