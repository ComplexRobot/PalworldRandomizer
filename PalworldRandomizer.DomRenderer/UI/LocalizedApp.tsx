import { type ReactNode, useLayoutEffect, useMemo } from "react";
import { useStore } from "zustand";
import { App } from "./App.tsx";
import type { IGameFilesCommands } from "./GameFiles/IGameFilesCommands.ts";
import type { IUIHost } from "./Host/IUIHost.js";
import type { ILanguage } from "./Languages/ILanguage.ts";
import { type LanguageTexts, TextsIn, TextsLanguage } from "./Languages/LanguageTexts.ts";
import type { ILicensesCommands } from "./Licenses/ILicensesCommands.ts";
import type { IPageServices } from "./Pages/IPageServices.ts";
import type { IRandomizerCommands } from "./Randomizer/IRandomizerCommands.ts";
import type { ISettingsCommands } from "./Settings/ISettingsCommands.ts";
import { StripEnd } from "./StripEnd/StripEnd.tsx";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";

/** What the UI shows and does in each language. */
interface ILocalizedAppProperties {
    /** The host that shows the UI. */
    readonly Host: IUIHost;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The licenses of everything of others that the app ships. */
    readonly Licenses: ILicensesCommands;

    /** The game files, or null when the host offers none. */
    readonly GameFiles: IGameFilesCommands | null;

    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The settings, which hold the chosen language. */
    readonly Settings: ISettingsCommands;

    /** The settings of the randomizer. */
    readonly Randomizer: IRandomizerCommands;

    /** The languages that the user can choose, in their order. */
    readonly Languages: readonly ILanguage[];

    /** The texts of each language that has a file, by the code of the language. */
    readonly LanguageTexts: LanguageTexts;
}

/**
 * The whole UI in the chosen language, with the controls that choose it at the end of the strip. The page states the
 * language of its texts.
 */
export function LocalizedApp(properties: ILocalizedAppProperties): ReactNode {
    const { Tabs: tabs, Licenses: licenses, Settings: settings, Languages: languages } = properties;
    const { Host: host, Randomizer: randomizer, GameFiles: gameFiles, LanguageTexts: languageTexts } = properties;
    const dotNet = typeof host.DotNet === "string" ? null : host.DotNet;
    const { Language: code } = useStore(settings.State);
    const texts = useMemo(() => TextsIn(languageTexts, code), [languageTexts, code]);
    const services = useMemo((): IPageServices => ({
        Licenses: licenses, Settings: settings, Randomizer: randomizer, Languages: languages, GameFiles: gameFiles,
        DotNet: dotNet,
    }), [licenses, settings, randomizer, languages, gameFiles, dotNet]);
    const language = TextsLanguage(languageTexts, code);
    useLayoutEffect(() => {
        document.documentElement.lang = language;
    }, [language]);
    return <App Host={host} Tabs={tabs} Services={services} Toasts={properties.Toasts} Texts={texts}>
        <StripEnd Tabs={tabs} Settings={settings} Languages={languages} Texts={texts} />
    </App>;
}