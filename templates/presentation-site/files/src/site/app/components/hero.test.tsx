import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { Hero } from "~/components/hero";

it("has the title as the main heading, and the lead below it", () => {
  render(<Hero title="A title" lead="A lead" />);
  const heading = screen.getByRole("heading", { level: 1, name: "A title" });
  expect(heading.nextElementSibling).toHaveTextContent("A lead");
});
