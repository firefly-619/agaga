import { describe, expect, it } from "vitest";

import { getInvalidationKeysForTopic } from "./queryInvalidation";

describe("getInvalidationKeysForTopic", () => {
  it("invalidates session-related queries together", () => {
    expect(getInvalidationKeysForTopic("session.package.changed")).toEqual([
      "session",
      "summary",
      "graphs",
    ]);
  });

  it("invalidates publish jobs for publish topics", () => {
    expect(getInvalidationKeysForTopic("publish.job.completed")).toEqual(["publish-jobs"]);
  });

  it("invalidates graph workspace queries for graph document topics", () => {
    expect(getInvalidationKeysForTopic("graphs.document.saved")).toEqual([
      "graphs",
      "graph-document",
      "graph-inspector",
      "graph-validation",
    ]);
  });

  it("ignores unrelated topics", () => {
    expect(getInvalidationKeysForTopic("tools.open.requested")).toEqual([]);
  });
});
