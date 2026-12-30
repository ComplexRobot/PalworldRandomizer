import type { PageMessage } from "./PageMessage.ts";

/** What both hosts answered in one page. */
export type HostReport = Pick<Extract<PageMessage, { readonly Kind: "Answers" }>, "Real" | "MadeUp">;