import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router";
import { expect, it } from "vitest";

import NotFound from "~/routes/not-found";

it("offers a way back", () => {
  render(<NotFound />, { wrapper: MemoryRouter });
  expect(screen.getByRole("link")).toHaveAttribute("href", "/");
});
