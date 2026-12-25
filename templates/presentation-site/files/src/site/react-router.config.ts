import type { Config } from "@react-router/dev/config";

export default {
  // There is no server. Every page is made when the site is built. For a route with a
  // parameter, such as `/news/:id`, list each page here instead of `true`.
  ssr: false,
  prerender: true,
} satisfies Config;
