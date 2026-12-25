import Container from "@mui/material/Container";
import CssBaseline from "@mui/material/CssBaseline";
import InitColorSchemeScript from "@mui/material/InitColorSchemeScript";
import { ThemeProvider } from "@mui/material/styles";
import type { ReactNode } from "react";
import {
  isRouteErrorResponse,
  Links,
  Meta,
  Outlet,
  Scripts,
  ScrollRestoration,
  useRouteError,
} from "react-router";

import { APP_NAME } from "~/app-name";
import { AppHeader } from "~/components/app-header";
import { Message } from "~/components/message";
import { theme } from "~/theme";

/** The document that every screen is in. */
export function Layout(props: { children: ReactNode }) {
  return (
    <html lang="en" suppressHydrationWarning>
      <head>
        <meta charSet="utf-8" />
        <meta name="viewport" content="width=device-width, initial-scale=1" />
        {/* For the time before the theme has loaded. */}
        <meta name="color-scheme" content="light dark" />
        <Meta />
        <Links />
      </head>
      <body>
        {/* Before anything is drawn, so that nobody sees the wrong colors first. */}
        <InitColorSchemeScript attribute="data-color-scheme" />
        {props.children}
        <ScrollRestoration />
        <Scripts />
      </body>
    </html>
  );
}

export function meta() {
  return [{ title: APP_NAME }];
}

/** What every screen has around it. */
function Shell(props: { children: ReactNode }) {
  return (
    <ThemeProvider theme={theme}>
      <CssBaseline enableColorScheme />
      <AppHeader />
      <Container component="main" sx={{ py: 4 }}>
        {props.children}
      </Container>
    </ThemeProvider>
  );
}

export default function Root() {
  return (
    <Shell>
      <Outlet />
    </Shell>
  );
}

/** What is in the page itself, until the application has loaded. */
export function HydrateFallback() {
  return <p style={{ fontFamily: "system-ui" }}>Loading…</p>;
}

/** What shows instead of a screen that failed. */
export function ErrorBoundary() {
  const error = useRouteError();
  return (
    <Shell>
      <Message title="Something went wrong">
        {isRouteErrorResponse(error)
          ? `${error.status} ${error.statusText}`
          : "Reload the page to try again."}
      </Message>
    </Shell>
  );
}
