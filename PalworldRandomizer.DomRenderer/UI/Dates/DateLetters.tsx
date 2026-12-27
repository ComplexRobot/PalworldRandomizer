import type { ReactNode } from "react";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { ExampleDate } from "./ExampleDate.ts";

/** What the list of the letters shows. */
interface IDateLettersProperties {
    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** The groups of letters that a date format can hold for each part of a date, with the name of the text about them. */
const _letters: readonly (readonly [readonly string[], string])[] = [
    [["yyyy", "yy"], "YearLettersText"],
    [["MM", "M"], "MonthLettersText"],
    [["dd", "d"], "DayLettersText"],
    [["HH", "H"], "LongHourLettersText"],
    [["hh", "h"], "ShortHourLettersText"],
    [["tt"], "HalfDayLettersText"],
    [["mm", "m"], "MinuteLettersText"],
    [["ss", "s"], "SecondLettersText"],
];

/** The letters of a date format, each group with what it gives in the example of a date, and what they mean. */
export function DateLetters(properties: IDateLettersProperties): ReactNode {
    return <div className="date-letters-place">
        <dl className="date-letters">
            {_letters.map(([groups, textName]) => <div key={textName}>
                <dt>{groups.join(", ")}</dt>
                <dd>{TextOf(properties.Texts, textName)}</dd>
                <dd>{groups.map(ExampleDate).join(", ")}</dd>
            </div>)}
        </dl>
    </div>;
}