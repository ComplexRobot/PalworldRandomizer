import type { IToastCommands } from "../Toasts/IToastCommands.ts";
import type { IUIHost } from "./IUIHost.js";

/**
 * Shows the UI in the page with what the host supplies, and settles once the whole UI shows. When the call returns, the
 * UI already reports each error that no code of the page handles to the host. Returns the toasts of the UI.
 */
export type UIStart = (host: IUIHost) => Promise<IToastCommands>;