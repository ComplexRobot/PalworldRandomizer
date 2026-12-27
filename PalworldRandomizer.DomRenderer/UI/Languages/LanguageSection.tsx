import type { ReactNode } from "react";
import { useStore } from "zustand";
import { ChoiceRow } from "../Settings/ChoiceRow.tsx";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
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
    return <ChoiceRow Label={TextOf(texts, "LanguageName")} Description={TextOf(texts, "LanguageDescription")}
        Choices={languages.map(language => language.code)} Current={CurrentLanguage(languages, code).code}
        NameOf={choice => CurrentLanguage(languages, choice).name} LanguageOf={choice => choice} OnChoose={choice => {
            settings.ChooseLanguage(choice);
        }} />;
}