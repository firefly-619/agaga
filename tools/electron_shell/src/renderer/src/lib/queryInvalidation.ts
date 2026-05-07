export type QueryNamespace =
  | "session"
  | "summary"
  | "graphs"
  | "graph-document"
  | "graph-inspector"
  | "graph-validation"
  | "publish-jobs";

export function getInvalidationKeysForTopic(topic: string): QueryNamespace[] {
  if (topic.startsWith("session.")) {
    return ["session", "summary", "graphs"];
  }
  if (topic === "graphs.focus.requested") {
    return [];
  }
  if (topic.startsWith("graphs.")) {
    return ["graphs", "graph-document", "graph-inspector", "graph-validation"];
  }
  if (topic.startsWith("publish.")) {
    return ["publish-jobs"];
  }
  return [];
}
