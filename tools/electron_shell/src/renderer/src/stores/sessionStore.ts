import { create } from "zustand";

import type { ServiceEvent } from "../lib/api";

type SessionStore = {
  serviceUrl: string;
  selectedGraphId: string;
  activeToolId: string;
  recentEvents: ServiceEvent[];
  setServiceUrl: (serviceUrl: string) => void;
  setSelectedGraphId: (graphId: string) => void;
  setActiveToolId: (toolId: string) => void;
  pushEvent: (event: ServiceEvent) => void;
  clearEvents: () => void;
};

export const useSessionStore = create<SessionStore>((set) => ({
  serviceUrl: "",
  selectedGraphId: "",
  activeToolId: "",
  recentEvents: [],
  setServiceUrl: (serviceUrl) => set({ serviceUrl }),
  setSelectedGraphId: (selectedGraphId) => set({ selectedGraphId }),
  setActiveToolId: (activeToolId) => set({ activeToolId }),
  pushEvent: (event) =>
    set((state) => {
      const recentEvents = [event, ...state.recentEvents].slice(0, 80);
      return { recentEvents };
    }),
  clearEvents: () => set({ recentEvents: [] }),
}));
