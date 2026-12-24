import type { ReactNode } from "react";
import type { ILanguage } from "../Languages/ILanguage.ts";
import { LanguageButton } from "../Languages/LanguageButton.tsx";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { SettingsButton } from "../Settings/SettingsButton.tsx";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { Texts } from "../Texts/Texts.ts";

/** What the controls at the end of the strip show and act on. */
interface IStripEndProperties {
    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "OpenSettings">;

    /** The settings, which hold the chosen language. */
    readonly Settings: ISettingsCommands;

    /** The languages that the user can choose, in their order. */
    readonly Languages: readonly ILanguage[];

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The controls at the end of the strip: the language button and the settings button. */
export function StripEnd(properties: IStripEndProperties): ReactNode {
    const { Tabs: tabs, Texts: texts } = properties;
    return <div className="strip-end">
        <LanguageButton Languages={properties.Languages} Settings={properties.Settings} Texts={texts} />
        <SettingsButton Texts={texts} OnClick={() => {
            tabs.OpenSettings();
        }} />
    </div>;
}