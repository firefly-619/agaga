import { Component, type ErrorInfo, type ReactNode } from "react";

type RendererErrorBoundaryProps = {
  children: ReactNode;
};

type RendererErrorBoundaryState = {
  error: Error | null;
  componentStack: string;
};

export class RendererErrorBoundary extends Component<
  RendererErrorBoundaryProps,
  RendererErrorBoundaryState
> {
  state: RendererErrorBoundaryState = {
    error: null,
    componentStack: "",
  };

  static getDerivedStateFromError(error: Error): RendererErrorBoundaryState {
    return {
      error,
      componentStack: "",
    };
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error("Renderer crashed", error, info);
    this.setState({
      error,
      componentStack: info.componentStack ?? "",
    });
  }

  render(): ReactNode {
    const { error, componentStack } = this.state;
    if (!error) {
      return this.props.children;
    }

    return (
      <main className="startup" data-testid="renderer-error-screen">
        <div className="startup__card startup__card--error">
          <div className="brand-mark">ERR</div>
          <h1>Renderer 启动失败</h1>
          <p>
            Electron 壳体已经启动，但 renderer 在初始化仪表盘时崩溃。
            请使用下方错误详情定位失败边界。
          </p>
          <pre className="startup__error">
            {error.name}: {error.message}
            {componentStack ? `\n${componentStack.trim()}` : ""}
          </pre>
        </div>
      </main>
    );
  }
}
