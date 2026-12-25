import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { Message } from "~/components/message";

it("has a title, and what there is to say", () => {
  render(<Message title="Nothing found">Try another word.</Message>);
  expect(
    screen.getByRole("heading", { level: 1, name: "Nothing found" }),
  ).toBeInTheDocument();
  expect(screen.getByText("Try another word.")).toBeInTheDocument();
});
