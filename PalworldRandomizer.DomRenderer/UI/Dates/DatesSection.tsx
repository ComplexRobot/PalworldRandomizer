import { type ReactNode, useId } from "react";
import { useStore } from "zustand";
import { ChoiceRow } from "../Settings/ChoiceRow.tsx";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { Clocks } from "./Clock.ts";
import { ClockOf, DateOrderOf, DateTimeFormat } from "./DateForm.ts";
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

/** The section of Setup with the form of the dates that the app shows and the date format for file names. */
export function DatesSection(properties: IDatesSectionProperties): ReactNode {
    const { Settings: settings, Texts: texts } = properties;
    const state = useStore(settings.State);
    const titleId = useId();

    /** The name of the choice in a dropdown. */
    function NameOf(choice: string): string {
        return TextOf(texts, `${choice}Name`);
    }

    return <section className="setup-section dates" aria-labelledby={titleId}>
        <h2 id={titleId}>{TextOf(texts, "DatesSectionName")}</h2>
        <ChoiceRow Label={TextOf(texts, "DateOrderName")} Description={TextOf(texts, "DateOrderDescription")}
            Choices={DateOrders} Current={DateOrderOf(state, state.Language)} NameOf={NameOf} OnChoose={order => {
                settings.ChooseDates({ DateOrder: order });
            }} />
        <ChoiceRow Label={TextOf(texts, "DateSeparatorName")} Description={TextOf(texts, "DateSeparatorDescription")}
            Choices={DateSeparators} Current={state.DateSeparator} NameOf={NameOf} OnChoose={separator => {
                settings.ChooseDates({ DateSeparator: separator });
            }} />
        <ChoiceRow Label={TextOf(texts, "ClockName")} Description={TextOf(texts, "ClockDescription")}
            Choices={Clocks} Current={ClockOf(state, state.Language)} NameOf={NameOf} OnChoose={clock => {
                settings.ChooseDates({ Clock: clock });
            }} />
        <ExampleRow Label={TextOf(texts, "DateExampleName")} Description={TextOf(texts, "DateExampleDescription")}
            Example={ExampleDate(DateTimeFormat(state, state.Language))} />
        <FileDateFormatRows Settings={settings} Texts={texts} />
    </section>;
}