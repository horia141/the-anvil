import { createTheme } from "@mui/material/styles";

/** The look of every component. The colors are in design/README.md. */
export const theme = createTheme({
  colorSchemes: { light: true, dark: true },
  cssVariables: { colorSchemeSelector: "data-color-scheme" },
});
