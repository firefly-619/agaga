import type { ReactNode } from "react";

export function ShellLayout(props: {
  navigation: ReactNode;
  topbar: ReactNode;
  inspector: ReactNode;
  children: ReactNode;
}) {
  const { navigation, topbar, inspector, children } = props;

  return (
    <div className="shell" data-testid="shell-layout">
      {navigation}
      <div className="shell__workspace">
        {topbar}
        <div className="shell__body">
          <main className="workspace-main" data-testid="workspace-main">
            {children}
          </main>
          {inspector}
        </div>
      </div>
    </div>
  );
}
