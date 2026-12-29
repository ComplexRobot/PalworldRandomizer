import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import { ChoiceRow } from "../Settings/ChoiceRow.tsx";
import { DescriptionButtonWords } from "../Settings/DescriptionButtonWords.ts";
import type { IRowLook } from "../Settings/IRowLook.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { Clocks } from "./Clock.ts";
import { DateTimeFormat } from "./DateForm.ts";
import { DateOrders } from "./DateOrder.ts";
import { DateSeparators } from "./DateSeparator.ts";
import { ExampleDate } from "./ExampleDate.ts";
import { ExampleRow } from "./ExampleRow.tsx";
import { FileDateFormatRows } from "./FileDateFormatRows.tsx";

/** What the section about dates and times shows and changes. */
interface IDatesSectionProperties {
    /** The settings, which hold the form of dates and the language that it follows. */
    readonly Settings: ISettingsCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What the row of a setting that can follow the language shows and does. */
interface ILanguageChoiceRowProperties<Choice extends string> extends IRowLook {
    /** The choices behind that of the language, in the order of the dropdown. */
    readonly Choices: readonly Choice[];

    /** The choice of the user, or null while the setting follows the language. */
    readonly Chosen: Choice | null;

    /** The name of a choice, as the user reads it. */
    readonly NameOf: (choice: string) => string;

    /** Takes the choice of the user, or null when the setting is to follow the language. */
    readonly OnChoose: (choice: Choice | null) => void;
}

/** The choice of a dropdown with which its setting follows the language. */
const _sameAsLanguage = "SameAsLanguage";

/** The row of a setting that follows the language of the app until the user picks another choice than the first one. */
function LanguageChoiceRow<Choice extends string>(properties: ILanguageChoiceRowProperties<Choice>): ReactNode {
    const { Choices: choices, Chosen: chosen, OnChoose: onChoose, ...row } = properties;
    return <ChoiceRow {...row} Choices={[_sameAsLanguage, ...choices]} Current={chosen ?? _sameAsLanguage}
        OnChoose={choice => {
            onChoose(choice === _sameAsLanguage ? null : choice);
        }} />;
}

/** The section of Setup with the form of the dates that the app shows and the date format for file names. */
export function DatesSection(properties: IDatesSectionProperties): ReactNode {
    const { Settings: settings, Texts: texts } = properties;
    const state = useStore(settings.State);
    const titleId = useId();
    const buttonWords = DescriptionButtonWords(texts);

    /** The name of the choice in a dropdown. */
    function NameOf(choice: string): string {
        return TextOf(texts, `${choice}Name`);
    }

    return <section className="setup-section dates" aria-labelledby={titleId}>
        <h2 id={titleId}>{TextOf(texts, "DatesSectionName")}</h2>
        <LanguageChoiceRow Label={TextOf(texts, "DateOrderName")} Description={TextOf(texts, "DateOrderDescription")}
            ButtonWords={buttonWords} Choices={DateOrders} Chosen={state.DateOrder} NameOf={NameOf} OnChoose={order => {
                settings.ChooseDates({ DateOrder: order });
            }} />
        <ChoiceRow Label={TextOf(texts, "DateSeparatorName")} Description={TextOf(texts, "DateSeparatorDescription")}
            ButtonWords={buttonWords} Choices={DateSeparators} Current={state.DateSeparator} NameOf={NameOf}
            OnChoose={separator => {
                settings.ChooseDates({ DateSeparator: separator });
            }} />
        <LanguageChoiceRow Label={TextOf(texts, "ClockName")} Description={TextOf(texts, "ClockDescription")}
            ButtonWords={buttonWords} Choices={Clocks} Chosen={state.Clock} NameOf={NameOf} OnChoose={clock => {
                settings.ChooseDates({ Clock: clock });
            }} />
        <ExampleRow Label={TextOf(texts, "DateExampleName")} Description={TextOf(texts, "DateExampleDescription")}
            ButtonWords={buttonWords} Example={ExampleDate(DateTimeFormat(state, state.Language))} />
        <FileDateFormatRows Settings={settings} Texts={texts} />
    </section>;
}