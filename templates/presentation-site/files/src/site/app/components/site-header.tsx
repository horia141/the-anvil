import { Link } from "react-router";

import { SITE_NAME } from "~/site";

/** The top of every page, which leads back to the first one. */
export function SiteHeader() {
  return (
    <header className="wrap site-header">
      <Link to="/">{SITE_NAME}</Link>
    </header>
  );
}
