import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import type { ReactNode } from "react";

/** What a screen shows when there is nothing else to show, and why. */
export function Message(props: { title: string; children: ReactNode }) {
  return (
    <Stack spacing={1}>
      <Typography variant="h4" component="h1">
        {props.title}
      </Typography>
      <Typography color="textSecondary">{props.children}</Typography>
    </Stack>
  );
}
