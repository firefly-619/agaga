import { Handle, Position, type Node, type NodeProps } from "@xyflow/react";
import type { GraphDocumentNode } from "../../lib/api";

const PORT_LIST_OFFSET = 78;
const PORT_ROW_HEIGHT = 24;

export type GraphCanvasNodeData = {
  serialized: GraphDocumentNode;
  title: string;
  category: string;
  inputs: string[];
  outputs: string[];
  inputTypes: Record<string, string>;
  outputTypes: Record<string, string>;
  inputConstants: Record<string, unknown>;
  isFocused: boolean;
};

export type GraphCanvasFlowNode = Node<GraphCanvasNodeData, "graphNode">;

function portTop(index: number): number {
  return PORT_LIST_OFFSET + index * PORT_ROW_HEIGHT;
}

export function GraphCanvasNode({ data, selected }: NodeProps<GraphCanvasFlowNode>) {
  return (
    <div
      className={`graph-flow-node ${selected ? "is-selected" : ""} ${data.isFocused ? "is-focused" : ""}`.trim()}
    >
      <div className="graph-flow-node__kicker">{data.category || "节点"}</div>
      <div className="graph-flow-node__title">{data.title || "未命名节点"}</div>
      <div className="graph-flow-node__ports">
        <div className="graph-flow-node__port-column graph-flow-node__port-column--inputs">
          <span className="graph-flow-node__port-label">输入</span>
          {data.inputs.length > 0 ? (
            data.inputs.map((port, index) => (
              <div key={`input-${port}`} className="graph-flow-node__port-row">
                <Handle
                  type="target"
                  position={Position.Left}
                  id={port}
                  className="graph-flow-node__handle graph-flow-node__handle--input"
                  style={{ top: portTop(index) }}
                />
                <span className="graph-flow-node__port-name">{port}</span>
                <span className="graph-flow-node__port-type">
                  {data.inputTypes[port] || (port in data.inputConstants ? "常量" : "输入")}
                </span>
              </div>
            ))
          ) : (
            <div className="graph-flow-node__port-empty">无输入</div>
          )}
        </div>
        <div className="graph-flow-node__port-column graph-flow-node__port-column--outputs">
          <span className="graph-flow-node__port-label">输出</span>
          {data.outputs.length > 0 ? (
            data.outputs.map((port, index) => (
              <div key={`output-${port}`} className="graph-flow-node__port-row graph-flow-node__port-row--output">
                <Handle
                  type="source"
                  position={Position.Right}
                  id={port}
                  className="graph-flow-node__handle graph-flow-node__handle--output"
                  style={{ top: portTop(index) }}
                />
                <span className="graph-flow-node__port-name">{port}</span>
                <span className="graph-flow-node__port-type">{data.outputTypes[port] || "输出"}</span>
              </div>
            ))
          ) : (
            <div className="graph-flow-node__port-empty">无输出</div>
          )}
        </div>
      </div>
    </div>
  );
}
