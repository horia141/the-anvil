import type { Config } from "@react-router/dev/config";

export default {
  // There is no server. The build makes a single page, and the browser does the rest.
  ssr: false,
} satisfies Config;
