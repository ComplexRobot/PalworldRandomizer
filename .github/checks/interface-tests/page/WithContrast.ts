import type { BrowserName } from "../../host-questions/BrowserName.ts";

/** The engines with contrast themes. Safari has none, so WebKit only answers the media query for one. */
export const WithContrast: readonly BrowserName[] = ["chromium", "firefox"];