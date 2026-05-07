import { useEffect, useState } from "react";
import type { QueryClient } from "@tanstack/react-query";

import type { GraphFocusEventPayload, ServiceEvent } from "../lib/api";
import { toEventSocketUrl } from "../lib/api";
import { getInvalidationKeysForTopic } from "../lib/queryInvalidation";

type ConnectionState = "connecting" | "online" | "degraded";

type UseServiceEventStreamOptions = {
  serviceUrl: string;
  queryClient: QueryClient;
  onEvent: (event: ServiceEvent) => void;
  onStatusTextChange: (message: string) => void;
  onFocusRequested?: (payload: GraphFocusEventPayload) => void;
};

export function useServiceEventStream({
  serviceUrl,
  queryClient,
  onEvent,
  onStatusTextChange,
  onFocusRequested,
}: UseServiceEventStreamOptions): ConnectionState {
  const [connectionState, setConnectionState] = useState<ConnectionState>("connecting");

  useEffect(() => {
    if (!serviceUrl) {
      setConnectionState("connecting");
      return;
    }

    setConnectionState("connecting");
    const socket = new WebSocket(toEventSocketUrl(serviceUrl));

    socket.onopen = () => {
      setConnectionState("online");
      onStatusTextChange("Electron 工作台已接入本地 Python 服务");
    };

    socket.onmessage = (event) => {
      const payload = JSON.parse(String(event.data ?? "{}")) as ServiceEvent;
      if (!payload?.topic || payload.topic === "service.heartbeat") {
        return;
      }

      onEvent(payload);
      if (payload.topic === "graphs.focus.requested" && onFocusRequested) {
        onFocusRequested(payload.payload as GraphFocusEventPayload);
      }
      for (const namespace of getInvalidationKeysForTopic(payload.topic)) {
        void queryClient.invalidateQueries({ queryKey: [namespace, serviceUrl] });
      }
      onStatusTextChange(`事件：${payload.topic.replaceAll(".", " / ")}`);
    };

    socket.onerror = () => {
      setConnectionState("degraded");
      onStatusTextChange("事件流连接异常，已切回轮询模式");
    };

    socket.onclose = () => {
      setConnectionState((current) => (current === "online" ? "degraded" : current));
    };

    return () => socket.close();
  }, [onEvent, onStatusTextChange, queryClient, serviceUrl]);

  return connectionState;
}
