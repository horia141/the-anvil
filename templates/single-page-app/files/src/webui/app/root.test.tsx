import { render, screen } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";
import { afterEach, expect, it, vi } from "vitest";

import Root, { ErrorBoundary } from "~/root";

afterEach(() => vi.restoreAllMocks());

function open(screenElement: React.ReactElement) {
  const routes = [
    {
      element: <Root />,
      errorElement: <ErrorBoundary />,
      children: [{ path: "/", element: screenElement }],
    },
  ];
  render(<RouterProvider router={createMemoryRouter(routes)} />);
}

it("shows a screen below the header", async () => {
  open(<p>A screen</p>);
  expect(await screen.findByRole("main")).toHaveTextContent("A screen");
  expect(screen.getByRole("banner")).toBeInTheDocument();
});

it("says so when a screen fails, without the details", async () => {
  // React and the router both report it as well.
  vi.spyOn(console, "error").mockImplementation(() => undefined);
  function Broken(): never {
    throw new Error("secret details");
  }
  open(<Broken />);
  const main = await screen.findByRole("main");
  expect(main).toHaveTextContent("Something went wrong");
  expect(main).not.toHaveTextContent("secret details");
});
