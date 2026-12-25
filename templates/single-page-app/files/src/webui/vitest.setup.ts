// Has every test start with an empty page, and adds checks such as `toBeInTheDocument`.
import "@testing-library/jest-dom/vitest";

import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(cleanup);
