import React from "react";
import ReactDOM from "react-dom/client";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MemoryRouter } from "react-router-dom";
import "@xyflow/react/dist/style.css";

import App from "./App";
import { RendererErrorBoundary } from "./components/RendererErrorBoundary";
import { useSessionStore } from "./stores/sessionStore";
import "./styles.css";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

async function resolveServiceUrl(): Promise<string> {
  const url = new URL(window.location.href);
  const fromQuery = url.searchParams.get("serviceUrl")?.trim();
  if (fromQuery) {
    return fromQuery;
  }
  const payload = await window.electronShell?.getServiceInfo?.();
  return String(payload?.url ?? "").trim();
}

async function bootstrap(): Promise<void> {
  const url = new URL(window.location.href);
  const initialRoute = url.searchParams.get("route")?.trim() || "/tools";
  let serviceUrl = "";
  try {
    serviceUrl = await resolveServiceUrl();
  } catch (error) {
    console.error("Failed to resolve Electron shell service URL", error);
  }
  useSessionStore.getState().setServiceUrl(serviceUrl);

  ReactDOM.createRoot(document.getElementById("root")!).render(
    <React.StrictMode>
      <QueryClientProvider client={queryClient}>
        <RendererErrorBoundary>
          <MemoryRouter initialEntries={[initialRoute]}>
            <App />
          </MemoryRouter>
        </RendererErrorBoundary>
      </QueryClientProvider>
    </React.StrictMode>,
  );
}

void bootstrap();
