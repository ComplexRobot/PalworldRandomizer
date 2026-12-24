import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import { PopUpList } from "../PopUps/PopUpList.tsx";
import { OpensOnClick } from "../PopUps/PopUpOpeners.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import type { ILanguage } from "./ILanguage.ts";
import { CurrentLanguage } from "./LanguageTexts.ts";

/** What the language button shows and does. */
interface ILanguageButtonProperties {
    /** The languages in the order of the list. */
    readonly Languages: readonly ILanguage[];

    /** The settings, which hold the chosen language. */
    readonly Settings: ISettingsCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What a flag shows. */
interface IFlagProperties {
    /** The two-letter code of the country. */
    readonly Country: string;

    /** Whether the picture loads with the page, or lazily once the flag comes into view. */
    readonly Loading: "eager" | "lazy";
}

/** The flag of a country, which only decorates. */
function Flag(properties: IFlagProperties): ReactNode {
    return <img className="flag" loading={properties.Loading} alt="" draggable={false}
        src={`Assets/Pictures/Flags/${properties.Country}.png`} />;
}

/**
 * The button with the flag of the current language, which opens the list of the languages. The list marks the current
 * language, and a pick chooses another one. The flags of the closed list do not hold up the start of the app.
 */
export function LanguageButton(properties: ILanguageButtonProperties): ReactNode {
    const { Languages: languages, Settings: settings } = properties;
    const name = TextOf(properties.Texts, "LanguageButtonName");
    const listId = useId();
    const { Language: code } = useStore(settings.State);
    const current = CurrentLanguage(languages, code);
    const rows = languages.map(language => ({
        Key: language.code,
        Content: <>
            <Flag Country={language.country} Loading="lazy" />
            <span lang={language.code}>{language.name}</span>
        </>,
        IsCurrent: language === current,

        /** Chooses the language. */
        OnPick() {
            settings.ChooseLanguage(language.code);
        },
    }));
    return <PopUpList Id={listId} Name={name} Alignment="Right" Rows={rows}>
        <button type="button" className="flat-button" aria-label={name} {...OpensOnClick(listId)}>
            <Flag Country={current.country} Loading="eager" />
            <SymbolText Name="ChevronDown" IsSmall />
        </button>
    </PopUpList>;
}