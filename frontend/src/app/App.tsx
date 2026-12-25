import { type ReactNode, useState } from "react";
import { createBrowserRouter, createMemoryRouter, type RouteObject } from "react-router";
import { RouterProvider } from "react-router/dom";
import { LanguageContext, pageLanguage } from "./i18n";
import { LiveProvider } from "./live";
import { withMoves } from "./moves";
import { screenRoutes } from "./routes";
import { Shell } from "./Shell";
import { ShellProvider, useShell } from "./shell-state";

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
  return (
    <LanguageContext.Provider value={shell?.language ?? pageLanguage()}>{children}</LanguageContext.Provider>
  );
}

/** The app in the browser. */
export function App() {
  const [router] = useState(() => withMoves(createBrowserRouter(routeObjects())));
  return (
    <LiveProvider>
      <ShellProvider>
        <WithLanguage>
          <RouterProvider router={router} />
        </WithLanguage>
      </ShellProvider>
    </LiveProvider>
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
