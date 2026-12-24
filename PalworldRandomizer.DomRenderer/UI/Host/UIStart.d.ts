import type { IUIHost } from "./IUIHost.js";

/**
 * Shows the UI in the page with what the host supplies, and settles once the whole UI shows. When the call returns, the
 * UI already reports each error that no code of the page handles to the host.
 */
export type UIStart = (host: IUIHost) => Promise<void>;