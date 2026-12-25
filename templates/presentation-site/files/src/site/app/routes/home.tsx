import { Hero } from "~/components/hero";
import { SITE_NAME } from "~/site";

const DESCRIPTION = "What this is, in a sentence. Nothing here yet.";

/** What search engines and shared links show. */
export function meta() {
  return [
    { title: SITE_NAME },
    { name: "description", content: DESCRIPTION },
    { property: "og:title", content: SITE_NAME },
    { property: "og:description", content: DESCRIPTION },
  ];
}

export default function Home() {
  return <Hero title={SITE_NAME} lead={DESCRIPTION} />;
}
