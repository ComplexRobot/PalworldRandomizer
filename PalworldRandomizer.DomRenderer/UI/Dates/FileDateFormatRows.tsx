import type { ReactNode } from "react";
import { useStore } from "zustand";
import { WarningMark } from "../PopUps/WarningMark.tsx";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { SettingRow } from "../Settings/SettingRow.tsx";
import { useTypedText } from "../Shared/TypedText.tsx";
import { WrappedTextBox } from "../Shared/WrappedTextBox.tsx";
import { TextOf, type Texts, TextWith } from "../Texts/Texts.ts";
import { DateLetters } from "./DateLetters.tsx";
import { ExampleDate } from "./ExampleDate.ts";
import { ExampleRow } from "./ExampleRow.tsx";
import { FileDateFormatFault } from "./FileDateFormat.ts";

/** What the rows of the date format for file names show and change. */
interface IFileDateFormatRowsProperties {
    /** The settings, which hold the format. */
    readonly Settings: ISettingsCommands;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/**
 * The text box with the date format for file names, an example of a name and what the letters mean. The example follows
 * the text at each key. A format that is not good has a warning. The page then says why, which a screen reader tells at
 * that moment, and names the saved one, which stays in use and which the example shows. Another saved format takes the
 * place of a text that does not count yet.
 */
export function FileDateFormatRows(properties: IFileDateFormatRowsProperties): ReactNode {
    const { Settings: settings, Texts: texts } = properties;
    const { FileDateFormat: saved } = useStore(settings.State);
    const [typed, handlers] = useTypedText(saved, format => {
        const isGood = FileDateFormatFault(format) === null;

        if (isGood && format !== saved) {
            settings.ChooseDates({ FileDateFormat: format });
        }

        return isGood;
    });
    const text = typed ?? saved;
    const fault = FileDateFormatFault(text);
    return <>
        <SettingRow Label={TextOf(texts, "FileDateFormatName")}
            Description={TextOf(texts, "FileDateFormatDescription")}>
            {attributes => <div className="date-text">
                <WrappedTextBox {...attributes} value={text} aria-invalid={fault !== null} {...handlers} />
                {fault !== null && <WarningMark Text={fault(texts)} />}
            </div>}
        </SettingRow>
        <p className="format-in-use" aria-live="polite">
            {fault !== null && `${fault(texts)} ${TextWith(texts, "FileDateFormatInUseText", saved)}`}
        </p>
        <ExampleRow Label={TextOf(texts, "FileNameExampleName")}
            Description={TextOf(texts, "FileNameExampleDescription")}
            Example={`${ExampleDate(fault === null ? text : saved)}.csv`} />
        <DateLetters Texts={texts} />
    </>;
}