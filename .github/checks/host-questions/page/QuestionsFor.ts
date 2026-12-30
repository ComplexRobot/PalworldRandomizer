import { IsDesktop, type MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import type { Situation } from "../Situation.ts";
import { FileQuestions, KeptFilesQuestion } from "./FileQuestions.ts";
import {
    DotNetEndQuestion, EarlyDataQuestion, GameDataQuestions, KeptRequestQuestion, WaitingRequestQuestion,
} from "./GameDataQuestions.ts";
import type { IQuestion } from "./IQuestion.ts";
import { EndToastQuestion, EntryQuestions, ReportQuestion } from "./LogQuestions.ts";
import { LostAnswerQuestion, PageQuestions } from "./PageQuestions.ts";
import {
    DotNetQuestions, EarlyStartQuestion, IconQuestions, LockedIconQuestion, PartsQuestion,
} from "./SmallQuestions.ts";
import { FoundTextQuestions, StorageQuestions } from "./StorageQuestions.ts";
import { WindowQuestions } from "./WindowQuestions.ts";

/** The questions before .NET runs, which it does only once the UI has started. */
export function EarlyQuestions(): readonly IQuestion[] {
    return [PartsQuestion(), EarlyStartQuestion(), KeptFilesQuestion(), ...FoundTextQuestions(), EarlyDataQuestion()];
}

/** The questions after the usual start. That about the end of .NET comes last, because nothing starts it again. */
function UsualQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return [
        ...DotNetQuestions(), WaitingRequestQuestion(), KeptRequestQuestion(), ...StorageQuestions(),
        ...FileQuestions(), ...WindowQuestions(), ...GameDataQuestions(), ...IconQuestions(),
        ...IsDesktop(system) ? PageQuestions() : [], LockedIconQuestion(), ReportQuestion(), DotNetEndQuestion(),
        ...EntryQuestions(system, "Usual"), ...IsDesktop(system) ? [EndToastQuestion()] : [],
    ];
}

/** The questions after the start of the UI. */
export function LaterQuestions(system: MadeUpSystem, situation: Situation): readonly IQuestion[] {
    switch (situation) {
        case "Usual":
            return UsualQuestions(system);
        case "LostAnswer":
            return [LostAnswerQuestion()];
        case "FirstStart":
        case "FileForDotNet":
        case "HeldWebView":
        case "CrashingDotNet":
        case "NoWorker":
        case "UselessWorker":
        case "NoDotNet":
        case "NoMemory":
        case "BrokenDotNet":
            return [...DotNetQuestions(), WaitingRequestQuestion(), ...EntryQuestions(system, situation)];
    }
}