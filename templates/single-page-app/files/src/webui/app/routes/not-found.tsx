import Link from "@mui/material/Link";
import { Link as RouterLink } from "react-router";

import { Message } from "~/components/message";

export default function NotFound() {
  return (
    <Message title="There is nothing here">
      The address may be wrong, or what was here is gone.{" "}
      <Link component={RouterLink} to="/">
        Go to the start
      </Link>
    </Message>
  );
}
