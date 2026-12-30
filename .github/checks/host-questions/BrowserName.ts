/** The browsers that the questions run in, by their names in Playwright. WebKit is the engine of Safari. */
export const BrowserNames = ["chromium", "firefox", "webkit"] as const;

/** The name of one of these browsers. */
export type BrowserName = (typeof BrowserNames)[number];