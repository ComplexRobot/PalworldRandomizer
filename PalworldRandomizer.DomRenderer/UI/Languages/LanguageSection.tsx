import type { ReactNode } from "react";
import { useStore } from "zustand";
import { DescriptionButtonWords } from "../Settings/DescriptionButtonWords.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { SettingRow } from "../Settings/SettingRow.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { ILanguage } from "./ILanguage.ts";
import { CurrentLanguage } from "./LanguageTexts.ts";

/** What the section of the language shows and does. */
interface ILanguageSectionProperties {
    /** The languages in the order of the dropdown. */
    readonly Languages: readonly ILanguage[];

    /** The settings, which hold the chosen language. */
    readonly Settings: ISettingsCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The section of Setup with the dropdown that chooses the language, as the language button does. */
export function LanguageSection(properties: ILanguageSectionProperties): ReactNode {
    const { Languages: languages, Settings: settings, Texts: texts } = properties;
    const { Language: code } = useStore(settings.State);
    return <SettingRow Label={TextOf(texts, "LanguageButtonName")} Description={TextOf(texts, "LanguageDescription")}
        ButtonWords={DescriptionButtonWords(texts)}>
        {attributes => <select {...attributes} className="select-box" value={CurrentLanguage(languages, code).code}
            onChange={event => {
                settings.ChooseLanguage(event.target.value);
            }}>
            {languages.map(language => <option key={language.code} value={language.code} lang={language.code}>
                {language.name}
            </option>)}
        </select>}
    </SettingRow>;
}