import { PageTexts } from "../../../../PalworldRandomizer.DomRenderer/UI/Languages/PageTexts.ts";
import { TextOf } from "../../../../PalworldRandomizer.DomRenderer/UI/Texts/Texts.ts";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import { HostEntry, LoggedTexts } from "../ExpectedEntries.ts";
import { HoldsAll } from "../HoldsAll.ts";
import type { Situation } from "../Situation.ts";
import type { IQuestion } from "./IQuestion.ts";
import { Comes, Until } from "./Waiting.ts";

/** The milliseconds after which an entry is late. */
const _limit = 5000;

/** The most milliseconds of the wait for an entry of the host. */
const _mostWait = 3000;

/** The question about the texts that the UI reports. */
export function ReportQuestion(): IQuestion {
    return {
        Name: "ReportError: the entries of two texts",
        Limit: _limit,

        /** Reports both texts and reads the log. */
        async Ask({ Host: host, Hand: hand }) {
            const before = await hand.ReadLog();
            let entries = before;
            LoggedTexts.forEach(text => {
                host.ReportError(text);
            });
            await Until("the entries of both texts", async () => {
                entries = await hand.ReadLog();
                return entries.length >= before.length + LoggedTexts.length;
            });
            return entries.slice(before.length);
        },
    };
}

/** The question whether the host itself writes an entry with the parts. The driver looks at all entries at the end. */
function EntryQuestion(name: string, parts: readonly string[]): IQuestion {
    return {
        Name: `Log: ${name}`,
        Limit: _limit,
        Expected: null,

        /** Waits for the entry. Gives all entries when it does not come. */
        async Ask({ Hand: hand }) {
            let entries: readonly string[] = [];
            const isThere = await Comes(async () => {
                entries = await hand.ReadLog();
                return entries.some(entry => HoldsAll(entry, parts));
            }, _mostWait);
            return isThere ? null : entries;
        },
    };
}

/** The question about the entry that the host itself writes in the start, if it writes one. */
export function EntryQuestions(system: MadeUpSystem, situation: Situation): readonly IQuestion[] {
    const entry = HostEntry(system, situation);
    return entry === null ? [] : [EntryQuestion("the entry of the host about the start", entry)];
}

/** The question about the toasts of a start of the desktop app in which the .NET program ends or crashes. */
export function EndToastQuestion(): IQuestion {
    return {
        Name: "Toasts: the one toast of the start, about the end of the .NET program",
        Limit: _limit,
        Expected: [TextOf(PageTexts(), "ProgramFaultTitle")],

        /** Waits for the toast. */
        async Ask({ Notes: notes }) {
            await Comes(() => (notes?.Toasts.Titles.length ?? 0) > 0, _mostWait);
            return [...notes?.Toasts.Titles ?? []];
        },
    };
}