import { SITE_NAME } from "~/site";

/** The bottom of every page. */
export function SiteFooter() {
  return (
    <footer className="wrap site-footer">
      <p>{SITE_NAME}</p>
    </footer>
  );
}
