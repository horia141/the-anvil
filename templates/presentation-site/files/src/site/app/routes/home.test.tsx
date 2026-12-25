import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import Home, { meta } from "~/routes/home";
import { SITE_NAME } from "~/site";

it("says what the site is about", () => {
  render(<Home />);
  expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
    SITE_NAME,
  );
});

it("has a title and a description for search engines and shared links", () => {
  expect(meta()).toContainEqual({ title: SITE_NAME });
  expect(meta()).toContainEqual({
    name: "description",
    content: expect.stringMatching(/./),
  });
});
