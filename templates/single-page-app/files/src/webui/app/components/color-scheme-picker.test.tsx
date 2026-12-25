import { ThemeProvider } from "@mui/material/styles";
import { cleanup, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it } from "vitest";

import { ColorSchemePicker } from "~/components/color-scheme-picker";
import { theme } from "~/theme";

beforeEach(() => localStorage.clear());

function open() {
  render(
    <ThemeProvider theme={theme}>
      <ColorSchemePicker />
    </ThemeProvider>,
  );
}

it("follows the device until somebody picks", () => {
  open();
  expect(screen.getByRole("button", { name: "Auto" })).toBePressed();
});

it("changes the colors, and remembers it", async () => {
  open();
  await userEvent.click(screen.getByRole("button", { name: "Dark" }));
  expect(document.documentElement).toHaveAttribute("data-color-scheme", "dark");

  cleanup();
  open();
  expect(screen.getByRole("button", { name: "Dark" })).toBePressed();
});
