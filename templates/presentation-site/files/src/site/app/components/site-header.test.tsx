import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";

import { SiteHeader } from "~/components/site-header";
import { SITE_NAME } from "~/site";

it("leads to the first page", () => {
  render(<SiteHeader />, { wrapper: MemoryRouter });
  expect(screen.getByRole("link", { name: SITE_NAME })).toHaveAttribute(
    "href",
    "/",
  );
});
