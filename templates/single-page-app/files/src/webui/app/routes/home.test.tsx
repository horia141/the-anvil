import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { APP_NAME } from "~/app-name";
import Home from "~/routes/home";

it("has the name of the application", () => {
  render(<Home />);
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(APP_NAME);
});
