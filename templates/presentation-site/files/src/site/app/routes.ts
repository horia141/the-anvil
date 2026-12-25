import type { RouteConfig } from "@react-router/dev/routes";
import { index } from "@react-router/dev/routes";

// Every page the site has.
export default [index("routes/home.tsx")] satisfies RouteConfig;
