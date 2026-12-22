import type { IUIHost } from "./IUIHost.js";

/** Shows the UI in the page with what the host supplies, and settles once the whole UI shows. */
export type UIStart = (host: IUIHost) => Promise<void>;