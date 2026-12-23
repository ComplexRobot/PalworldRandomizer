import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import Languages from "../../PalworldRandomizer.Core/Metadata/Languages.yml";
import LanguageTexts from "../../PalworldRandomizer.Core/Metadata/Locales";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { CloseSplash } from "../Renderer/Splash.ts";
import { ShowDotNetSetup } from "./DotNet/DotNetToasts.ts";
import { HistoryShortcuts } from "./History/HistoryShortcuts.ts";
import type { IUIHost } from "./Host/IUIHost.js";
import type { UIStart } from "./Host/UIStart.js";
import { TextsIn } from "./Languages/LanguageTexts.ts";
import { LocalizedApp } from "./LocalizedApp.tsx";
import type { ISettingsCommands } from "./Settings/ISettingsCommands.ts";
import { PageStorage } from "./Settings/PageStorage.ts";
import { SettingsCommands } from "./Settings/SettingsCommands.ts";
import { IsMac } from "./Shared/System.ts";
import { ListenToShortcuts } from "./Shortcuts/Shortcuts.ts";
import { TabCommands } from "./Tabs/TabCommands.ts";
import { TabShortcuts } from "./Tabs/TabShortcuts.ts";
import { TextOf } from "./Texts/Texts.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

/** The version of the app, which the bundler puts in the place of this name. */
declare const AppVersion: string;

/** The selector of the element of the page that holds the UI. */
const _mountSelector = "#app";

/** The selector of the splash of the page, which covers the page until the whole UI is loaded. */
const _splashSelector = ".splash";

/** The element of the page that the selector finds, which must exist. */
function RequiredElement(selector: string): HTMLElement {
    const element = document.querySelector<HTMLElement>(selector);

    if (element === null) {
        throw new Error(`The page holds no element ${selector}`);
    }

    return element;
}

/** Hands the host the text of the error and shows its message in a toast that stays until the user closes it. */
function ReportError(host: IUIHost, toasts: IToastCommands, settings: ISettingsCommands, error: unknown): void {
    host.ReportError(ErrorText(error));
    toasts.Show({
        Title: TextOf(TextsIn(LanguageTexts, settings.State.getState().Language), "UnhandledErrorTitle"),
        Text: error instanceof Error ? error.message : String(error),
        Important: true,
    });
}

/** Reports each error that no code of the page handles, also those that React meets, to the host and the user. */
function ReportErrors(host: IUIHost, toasts: IToastCommands, settings: ISettingsCommands): void {
    window.addEventListener("error", event => {
        ReportError(host, toasts, settings, event.error ?? event.message);
    });
    window.addEventListener("unhandledrejection", event => {
        ReportError(host, toasts, settings, event.reason);
    });
}

/** The settings, which the storage of the page keeps. The host logs the errors of the storage. */
function SavedSettings(host: IUIHost): ISettingsCommands {
    /** Hands the host the text of the error of the storage. */
    function LogError(error: unknown): void {
        host.ReportError(ErrorText(error));
    }

    return new SettingsCommands(PageStorage(window, LogError), Languages, LogError);
}

/**
 * Draws the UI into the page, shows how an installation of .NET goes, does what the shortcuts ask and closes the splash
 * once the UI is loaded.
 */
export const StartUI: UIStart = async host => {
    const toasts = new ToastCommands();
    const settings = SavedSettings(host);
    ReportErrors(host, toasts, settings);

    if (host.DotNet !== null) {
        ShowDotNetSetup(host.DotNet, toasts, settings, LanguageTexts);
    }

    const mount = RequiredElement(_mountSelector);
    const splash = RequiredElement(_splashSelector);
    const tabs = new TabCommands();
    const isMac = IsMac();
    const tabShortcuts = TabShortcuts(tabs, isMac);
    ListenToShortcuts(document, () => new Map([...tabShortcuts, ...HistoryShortcuts(tabs, isMac)]));
    flushSync(() => {
        createRoot(mount).render(<LocalizedApp Host={host} Version={AppVersion} Tabs={tabs} Toasts={toasts}
            Settings={settings} Languages={Languages} LanguageTexts={LanguageTexts} />);
    });
    await CloseSplash(window, mount, splash);
};