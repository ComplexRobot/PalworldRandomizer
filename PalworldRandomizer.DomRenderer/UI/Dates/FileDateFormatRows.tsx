import { type ReactNode, useState } from "react";
import { useStore } from "zustand";
import { WarningMark } from "../PopUps/WarningMark.tsx";
import { DescriptionButtonWords } from "../Settings/DescriptionButtonWords.ts";
import type { ISettingsCommands } from "../Settings/ISettingsCommands.ts";
import { SettingRow } from "../Settings/SettingRow.tsx";
import { useCountedText } from "../Shared/CountedText.tsx";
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

/** A text that the user is typing in place of the saved format. */
interface ITypedFormat {
    /** The saved format. */
    readonly Saved: string;

    /** The text so far. */
    readonly Text: string;
}

/**
 * The text box with the date format for file names, an example of a name and what the letters mean. The example follows
 * the text at each key. A format that is not good has a warning. The page then says why, which a screen reader tells at
 * that moment, and names the saved one, which stays in use and which the example shows. Another saved format takes the
 * place of a text that does not count yet. A good text ends once it counts, so that it cannot come back when another
 * tab saves the format from before.
 */
export function FileDateFormatRows(properties: IFileDateFormatRowsProperties): ReactNode {
    const { Settings: settings, Texts: texts } = properties;
    const { FileDateFormat: saved } = useStore(settings.State);
    const [typed, setTyped] = useState<ITypedFormat | null>(null);
    const text = typed?.Saved === saved ? typed.Text : saved;
    const fault = FileDateFormatFault(text);
    const buttonWords = DescriptionButtonWords(texts);
    const handlers = useCountedText(() => {
        if (fault !== null) {
            return;
        }

        setTyped(null);

        if (text !== saved) {
            settings.ChooseDates({ FileDateFormat: text });
        }
    });
    return <>
        <SettingRow Label={TextOf(texts, "FileDateFormatName")}
            Description={TextOf(texts, "FileDateFormatDescription")} ButtonWords={buttonWords}>
            {attributes => <div className="date-text">
                <WrappedTextBox {...attributes} value={text} aria-invalid={fault !== null} onChange={event => {
                    setTyped({ Saved: saved, Text: event.target.value.replaceAll("\n", "") });
                }} {...handlers} />
                {fault !== null && <WarningMark Text={fault(texts)} />}
            </div>}
        </SettingRow>
        <p className="format-in-use" aria-live="polite">
            {fault !== null && `${fault(texts)} ${TextWith(texts, "FileDateFormatInUseText", saved)}`}
        </p>
        <ExampleRow Label={TextOf(texts, "FileNameExampleName")}
            Description={TextOf(texts, "FileNameExampleDescription")} ButtonWords={buttonWords}
            Example={`${ExampleDate(fault === null ? text : saved)}.csv`} />
        <DateLetters Texts={texts} />
    </>;
}