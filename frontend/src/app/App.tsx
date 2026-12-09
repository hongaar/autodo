import { type ReactNode, useState } from "react";
import { createBrowserRouter, createMemoryRouter, type RouteObject, RouterProvider } from "react-router";
import { LanguageContext } from "./i18n";
import { screenRoutes } from "./routes";
import { Shell } from "./Shell";
import { ShellProvider, useShell } from "./shell-state";

export const BASENAME = "/next";

export function routeObjects(): RouteObject[] {
  return [
    {
      element: <Shell />,
      children: screenRoutes.map((r) => ({ path: r.path, element: r.element, handle: r })),
    },
  ];
}

function WithLanguage({ children }: { children: ReactNode }) {
  const { shell } = useShell();
  return <LanguageContext.Provider value={shell?.language ?? "en"}>{children}</LanguageContext.Provider>;
}

/** The app in the browser, under /next/. */
export function App() {
  const [router] = useState(() => createBrowserRouter(routeObjects(), { basename: BASENAME }));
  return (
    <ShellProvider>
      <WithLanguage>
        <RouterProvider router={router} />
      </WithLanguage>
    </ShellProvider>
  );
}

/** The app at one address, for component tests. */
export function TestApp({ at = "/" }: { at?: string }) {
  const [router] = useState(() => createMemoryRouter(routeObjects(), { initialEntries: [at] }));
  return (
    <ShellProvider>
      <WithLanguage>
        <RouterProvider router={router} />
      </WithLanguage>
    </ShellProvider>
  );
}
