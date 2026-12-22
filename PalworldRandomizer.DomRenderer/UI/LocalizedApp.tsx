import { type ReactNode, useMemo } from "react";
import { useStore } from "zustand";
import { App } from "./App.tsx";
import type { IUIHost } from "./Host/IUIHost.js";
import type { ILanguage } from "./Languages/ILanguage.ts";
import { type LanguageTexts, TextsIn } from "./Languages/LanguageRules.ts";
import type { ISettingsCommands } from "./Settings/ISettingsCommands.ts";
import { StripEnd } from "./StripEnd/StripEnd.tsx";
import type { ITabCommands } from "./Tabs/ITabCommands.ts";
import type { IToastCommands } from "./Toasts/IToastCommands.ts";

/** What the UI shows and does in each language. */
interface ILocalizedAppProperties {
    /** The host that shows the UI. */
    readonly Host: IUIHost;

    /** The version of the app. */
    readonly Version: string;

    /** The tabs of the window. */
    readonly Tabs: ITabCommands;

    /** The toasts of the window. */
    readonly Toasts: IToastCommands;

    /** The settings, which hold the chosen language. */
    readonly Settings: ISettingsCommands;

    /** The languages that the user can choose, in their order. */
    readonly Languages: readonly ILanguage[];

    /** The texts of each language that has a file, by the code of the language. */
    readonly LanguageTexts: LanguageTexts;
}

/** The whole UI in the chosen language, with the controls that choose it at the end of the strip. */
export function LocalizedApp(properties: ILocalizedAppProperties): ReactNode {
    const { Tabs: tabs, Settings: settings, LanguageTexts: languageTexts } = properties;
    const { Language: code } = useStore(settings.State);
    const texts = useMemo(() => TextsIn(languageTexts, code), [languageTexts, code]);
    return <App Host={properties.Host} Version={properties.Version} Tabs={tabs} Toasts={properties.Toasts}
        Texts={texts}>
        <StripEnd Tabs={tabs} Settings={settings} Languages={properties.Languages} Texts={texts} />
    </App>;
}