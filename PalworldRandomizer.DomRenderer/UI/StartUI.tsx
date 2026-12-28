import { flushSync } from "react-dom";
import { createRoot } from "react-dom/client";
import Languages from "../../PalworldRandomizer.Core/Metadata/Languages.yml";
import LanguageTexts from "../../PalworldRandomizer.Core/Metadata/Locales";
import { ErrorMessage } from "../Renderer/ErrorMessage.ts";
import { ErrorText } from "../Renderer/ErrorText.ts";
import { CloseSplash, SplashSelector } from "../Renderer/Splash.ts";
import { ShowDotNetStart } from "./DotNet/DotNetStartToasts.ts";
import { ShowDotNetSetup } from "./DotNet/DotNetToasts.ts";
import { StartGameFiles } from "./GameFiles/StartGameFiles.ts";
import { HistoryShortcuts } from "./History/HistoryShortcuts.ts";
import type { IUIHost } from "./Host/IUIHost.js";
import type { UIStart } from "./Host/UIStart.js";
import { StartIcons } from "./Icons/StartIcons.ts";
import { LicensesCommands } from "./Licenses/LicensesCommands.ts";
import { LoadNotices } from "./Licenses/LoadNotices.ts";
import { LocalizedApp } from "./LocalizedApp.tsx";
import { TellFreeFocus } from "./Pages/PageEvents.ts";
import { FollowLoadedGame } from "./Randomizer/FollowLoadedGame.ts";
import { RandomizerRules } from "./Randomizer/RandomizerRules.ts";
import { StartRandomizer } from "./Randomizer/StartRandomizer.ts";
import { StartSettings } from "./Settings/StartSettings.ts";
import { IsFirefox } from "./Shared/Browser.ts";
import { CancelDrops } from "./Shared/Drops.ts";
import { ClickOncePerEnter } from "./Shared/HeldEnter.ts";
import { IsMac } from "./Shared/System.ts";
import { OpenMenusByKey } from "./Shortcuts/MenuKey.ts";
import { ListenToShortcuts } from "./Shortcuts/Shortcuts.ts";
import { TabCommands } from "./Tabs/TabCommands.ts";
import { RepeatedTabChords, TabShortcuts } from "./Tabs/TabShortcuts.ts";
import { TextOf } from "./Texts/Texts.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";
import { ToastCommands } from "./Toasts/ToastCommands.ts";

export { PageTexts } from "./Languages/PageTexts.ts";

/** The selector of the element of the page that holds the UI. */
const _mountSelector = "#app";

/** The element of the page that the selector finds, which must exist. */
function RequiredElement(selector: string): HTMLElement {
    const element = document.querySelector<HTMLElement>(selector);

    if (element === null) {
        throw new Error(`The page holds no element ${selector}`);
    }

    return element;
}

/** Hands the host the text of the error and shows its message in a toast that stays until the user closes it. */
function ReportError(host: IUIHost, toasts: IToastCommands, error: unknown): void {
    host.ReportError(ErrorText(error));
    toasts.Show({
        Title: texts => TextOf(texts, "UnhandledErrorTitle"),
        Text: () => ErrorMessage(error),
        Important: true,
    });
}

/**
 * Reports each error that no code of the page handles to the host and the user. A drawing guard takes those that React
 * meets while it draws.
 */
function ReportErrors(host: IUIHost, toasts: IToastCommands): void {
    window.addEventListener("error", event => {
        ReportError(host, toasts, event.error ?? event.message);
    });
    window.addEventListener("unhandledrejection", event => {
        ReportError(host, toasts, event.reason);
    });
}

/**
 * Draws the UI into the page, shows how an installation of .NET goes, brings back the game files, hands the settings of
 * the randomizer the lists of the loaded game, does what the shortcuts ask, cancels drops that no part of the UI takes
 * and the repeats of a held Enter on a button, opens context menus by the keyboard of a Mac, closes the splash once the
 * UI is loaded, and then gives the page the focus and tests the game files. From then on tells the user when the start
 * of .NET in the page fails or takes too long.
 */
export const StartUI: UIStart = async host => {
    const toasts = new ToastCommands();
    ReportErrors(host, toasts);
    CancelDrops(document);
    ClickOncePerEnter(document);
    const [settings, randomizer] = await Promise.all([
        StartSettings(host, toasts, Languages), StartRandomizer(host, toasts, RandomizerRules()),
    ]);

    if (host.DotNet !== null) {
        ShowDotNetSetup(host.DotNet, toasts);
    }

    const mount = RequiredElement(_mountSelector);
    const splash = RequiredElement(SplashSelector);
    const tabs = new TabCommands();
    const licenses = new LicensesCommands(LoadNotices, host);
    const gameFiles = StartGameFiles(host, settings, tabs, toasts, {
        /** Hands the host the text of the error. */
        Log(error) {
            host.ReportError(ErrorText(error));
        },

        /** Reports the error to the host and the user. */
        Show(error) {
            ReportError(host, toasts, error);
        },
    });

    if (gameFiles !== null) {
        FollowLoadedGame(gameFiles, randomizer);
    }

    const icons = StartIcons(host, gameFiles);
    const isMac = IsMac();
    const tabShortcuts = TabShortcuts(tabs, isMac, IsFirefox());
    ListenToShortcuts(document, () => new Map([...tabShortcuts, ...HistoryShortcuts(tabs, isMac)]), RepeatedTabChords);

    if (isMac) {
        OpenMenusByKey(document);
    }

    flushSync(() => {
        createRoot(mount).render(<LocalizedApp Host={host} Tabs={tabs} Licenses={licenses} Toasts={toasts}
            Settings={settings} Randomizer={randomizer} GameFiles={gameFiles} Icons={icons}
            Languages={Languages} LanguageTexts={LanguageTexts} />);
    });
    await CloseSplash(window, mount, splash);
    TellFreeFocus();
    gameFiles?.ShowPage();

    if (host.DotNetStart !== null) {
        ShowDotNetStart(host.DotNetStart, toasts);
    }

    return toasts;
};