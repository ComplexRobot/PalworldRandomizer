import { IsDesktop, type MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import type { Situation } from "../Situation.ts";
import { FileQuestions, KeptFilesQuestion, UnclickedPermissionQuestion } from "./FileQuestions.ts";
import {
    DotNetEndQuestion, EarlyDataQuestion, GameDataQuestions, KeptRequestQuestion, WaitingRequestQuestion,
} from "./GameDataQuestions.ts";
import type { IQuestion } from "./IQuestion.ts";
import { EndToastQuestion, EntryQuestions, ReportQuestion } from "./LogQuestions.ts";
import { LostAnswerQuestion, OpenedPageQuestion, PageQuestions } from "./PageQuestions.ts";
import {
    DotNetQuestions, EarlyStartQuestion, IconQuestions, LockedIconQuestion, PartsQuestion,
} from "./SmallQuestions.ts";
import { FirstSaveQuestion, FoundTextQuestions, StorageQuestions } from "./StorageQuestions.ts";
import { MinimizeQuestion, TitleQuestion, WindowQuestions } from "./WindowQuestions.ts";

/** The questions before .NET runs, which it does only once the UI has started. */
export function EarlyQuestions(): readonly IQuestion[] {
    return [
        UnclickedPermissionQuestion(), PartsQuestion(), EarlyStartQuestion(), KeptFilesQuestion(),
        ...FoundTextQuestions(), EarlyDataQuestion(),
    ];
}

/** The questions that the desktop app gets on Windows and Linux, or on Linux alone, where the driver can look. */
function SystemQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return [
        ...system === "Windows" || system === "Linux" ? [TitleQuestion()] : [],
        ...system === "Linux" ? [OpenedPageQuestion()] : [],
    ];
}

/**
 * The questions after the usual start. Those about the end of .NET and about the minimized window come last, because
 * nothing takes either back.
 */
function UsualQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return [
        ...DotNetQuestions(), WaitingRequestQuestion(), KeptRequestQuestion(), ...StorageQuestions(),
        ...FileQuestions(system), ...WindowQuestions(), ...SystemQuestions(system), ...GameDataQuestions(),
        ...IconQuestions(), ...IsDesktop(system) ? PageQuestions(system) : [], LockedIconQuestion(), ReportQuestion(),
        DotNetEndQuestion(), ...EntryQuestions(system, "Usual"),
        ...IsDesktop(system) ? [EndToastQuestion(), MinimizeQuestion()] : [],
    ];
}

/** The questions after a start in which something is wrong, or which is the first one. */
function OtherQuestions(system: MadeUpSystem, situation: Situation): readonly IQuestion[] {
    return [
        ...DotNetQuestions(), WaitingRequestQuestion(), ...EntryQuestions(system, situation),
        ...situation === "FirstStart" ? [FirstSaveQuestion()] : [],
        ...situation === "CrashingDotNet" ? [EndToastQuestion()] : [],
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
            return OtherQuestions(system, situation);
    }
}