import { type ReactNode, useLayoutEffect, useMemo } from "react";
import { useStore } from "zustand";
import { App } from "./App.tsx";
import type { IUIHost } from "./Host/IUIHost.js";
import { type LanguageTexts, TextsIn, TextsLanguage } from "./Languages/LanguageTexts.ts";
import type { IPageServices } from "./Pages/IPageServices.ts";
import { StripEnd } from "./StripEnd/StripEnd.tsx";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";

/** What the UI shows and does in each language. The host brings the installation of .NET along. */
interface ILocalizedAppProperties extends Omit<IPageServices, "DotNet"> {
    /** The host that shows the UI. */
    readonly Host: IUIHost;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The texts of each language that has a file, by the code of the language. */
    readonly LanguageTexts: LanguageTexts;
}

/**
 * The whole UI in the chosen language, with the controls that choose it at the end of the strip. The page states the
 * language of its texts.
 */
export function LocalizedApp(properties: ILocalizedAppProperties): ReactNode {
    const { Tabs: tabs, Licenses: licenses, Settings: settings, Languages: languages } = properties;
    const { Host: host, Randomizer: randomizer, GameFiles: gameFiles, Icons: icons } = properties;
    const { LanguageTexts: languageTexts } = properties;
    const dotNet = typeof host.DotNet === "string" ? null : host.DotNet;
    const { Language: code } = useStore(settings.State);
    const texts = useMemo(() => TextsIn(languageTexts, code), [languageTexts, code]);
    const services = useMemo((): IPageServices => ({
        Licenses: licenses, Settings: settings, Randomizer: randomizer, Languages: languages, GameFiles: gameFiles,
        Icons: icons, DotNet: dotNet,
    }), [licenses, settings, randomizer, languages, gameFiles, icons, dotNet]);
    const language = TextsLanguage(languageTexts, code);
    useLayoutEffect(() => {
        document.documentElement.lang = language;
    }, [language]);
    return <App Host={host} Tabs={tabs} Services={services} Toasts={properties.Toasts} Texts={texts}>
        <StripEnd Tabs={tabs} Settings={settings} Languages={languages} Texts={texts} />
    </App>;
}