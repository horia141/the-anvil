import AppBar from "@mui/material/AppBar";
import Link from "@mui/material/Link";
import Toolbar from "@mui/material/Toolbar";
import { Link as RouterLink } from "react-router";

import { APP_NAME } from "~/app-name";
import { ColorSchemePicker } from "~/components/color-scheme-picker";

/** The top of every screen, which leads back to the first one. */
export function AppHeader() {
  return (
    <AppBar position="static" color="default" elevation={0}>
      <Toolbar sx={{ justifyContent: "space-between", gap: 2 }}>
        <Link component={RouterLink} to="/" color="inherit" underline="none">
          {APP_NAME}
        </Link>
        <ColorSchemePicker />
      </Toolbar>
    </AppBar>
  );
}
