import { useColorScheme } from "@mui/material/styles";
import ToggleButton from "@mui/material/ToggleButton";
import ToggleButtonGroup from "@mui/material/ToggleButtonGroup";

/** Light, dark, or what the device has. The browser remembers it. */
export function ColorSchemePicker() {
  const { mode, setMode } = useColorScheme();
  return (
    <ToggleButtonGroup
      size="small"
      exclusive
      aria-label="Colors"
      value={mode ?? "system"}
      // It is null for a click on what is already picked.
      onChange={(_event, picked) => picked && setMode(picked)}
    >
      <ToggleButton value="light">Light</ToggleButton>
      <ToggleButton value="dark">Dark</ToggleButton>
      <ToggleButton value="system">Auto</ToggleButton>
    </ToggleButtonGroup>
  );
}
