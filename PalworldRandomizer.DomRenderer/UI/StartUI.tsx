import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import EnglishTexts from "../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { CloseSplash } from "../Renderer/Splash.ts";
import { App } from "./App.tsx";
import type { IUIHost } from "./Host/IUIHost.js";
import type { UIStart } from "./Host/UIStart.js";
import { ListenToShortcuts } from "./Shortcuts/Shortcuts.ts";
import { TabCommands } from "./Tabs/TabCommands.ts";
import { TabShortcuts } from "./Tabs/TabShortcuts.ts";

/** The selector of the element of the page that holds the UI. */
const _mountSelector = "#app";

/** The selector of the splash of the page, which covers the page until the whole UI is loaded. */
const _splashSelector = ".splash";

/** The words that the user agent of every browser and web view on a Mac holds. */
const _macWords = "Mac OS X";

/** The element of the page that the selector finds, which must exist. */
function RequiredElement(selector: string): HTMLElement {
    const element = document.querySelector<HTMLElement>(selector);

    if (element === null) {
        throw new Error(`The page holds no element ${selector}`);
    }

    return element;
}

/** Hands the host the text of each error that no code of the page handles, also those that React meets. */
function ReportErrors(host: IUIHost): void {
    window.addEventListener("error", event => {
        host.ReportError(ErrorText(event.error ?? event.message));
    });
    window.addEventListener("unhandledrejection", event => {
        host.ReportError(ErrorText(event.reason));
    });
}

/** Draws the UI into the page, does what its shortcuts ask and closes the splash once the UI is loaded. */
export const StartUI: UIStart = async host => {
    ReportErrors(host);
    const mount = RequiredElement(_mountSelector);
    const splash = RequiredElement(_splashSelector);
    const tabs = new TabCommands();
    ListenToShortcuts(document, TabShortcuts(tabs, navigator.userAgent.includes(_macWords)));
    flushSync(() => {
        createRoot(mount).render(<App Host={host} Tabs={tabs} Texts={EnglishTexts} />);
    });
    await CloseSplash(window, mount, splash);
};