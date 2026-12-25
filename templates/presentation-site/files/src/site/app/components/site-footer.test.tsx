import { render, screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { SiteFooter } from "~/components/site-footer";
import { SITE_NAME } from "~/site";

it("says whose site it is", () => {
  render(<SiteFooter />);
  expect(screen.getByRole("contentinfo")).toHaveTextContent(SITE_NAME);
});
