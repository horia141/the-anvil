import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";

import { APP_NAME } from "~/app-name";
import { AppHeader } from "~/components/app-header";

it("leads to the first screen", () => {
  render(<AppHeader />, { wrapper: MemoryRouter });
  expect(screen.getByRole("link", { name: APP_NAME })).toHaveAttribute(
    "href",
    "/",
  );
});
