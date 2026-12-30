// Takes the place of UI/StartUI.tsx in the page of a host. It draws no UI and asks the host for each thing that the UI
// asks a host for. Then it asks the made-up host the same questions in the same page, and hands both answers to the
// driver.
import { ErrorText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import type { GameFileName } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import type { IUIHost } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import type { UIStart } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/UIStart.js";
import { RecordAnswers } from "../../made-up-host/RecordAnswers.ts";
import type { IAnswer } from "../IAnswer.ts";
import type { IHostAnswers } from "../IHostAnswers.ts";
import { type IQuestionStart, IsQuestionStart } from "../IQuestionStart.ts";
import type { Situation } from "../Situation.ts";
import { AskAll, AskMadeUpAll } from "./AskAll.ts";
import { NewDriverLink } from "./DriverLinks.ts";
import { FileSource } from "./FileSource.ts";
import type { IAsked } from "./IAsked.ts";
import type { IDriverLink } from "./IDriverLink.ts";
import type { IHand } from "./IHand.ts";
import { MadeUpHand, NewQuestionHost, StartDotNet } from "./MadeUpHand.ts";
import { PageNotes } from "./PageNotes.ts";
import { EarlyQuestions, LaterQuestions } from "./QuestionsFor.ts";
import { RealHand } from "./RealHand.ts";

export { PageTexts } from "../../../../PalworldRandomizer.DomRenderer/UI/Languages/PageTexts.ts";

/** The files that the visit before has the browser remember, by their names in the folder of the questions. */
const _kept: Readonly<Record<GameFileName, string>> = { Archive: "Kept.pak", Mappings: "Kept.usmap" };

/** What a question gets for the host. */
function AskedOf(host: IUIHost, hand: IHand, notes: PageNotes | null): IAsked {
    return { Host: host, Hand: hand, Files: new FileSource(host, hand), Notes: notes, Left: new Map() };
}

/** Hands the host each error that no code of the page handles, as the UI does in whose place this script stands. */
function ReportErrors(host: IUIHost): void {
    addEventListener("error", event => {
        host.ReportError(ErrorText(event.error ?? event.message));
    });
    addEventListener("unhandledrejection", event => {
        host.ReportError(ErrorText(event.reason));
    });
}

/** Asks the made-up host all questions of the situation. */
async function AskMadeUp(system: IQuestionStart["System"], situation: Situation): Promise<IHostAnswers> {
    const host = NewQuestionHost(system, situation);
    const asked = AskedOf(host.UI, new MadeUpHand(system, host), null);
    const early = await AskMadeUpAll(EarlyQuestions(), asked);
    StartDotNet(host, situation);
    const later = await AskMadeUpAll(LaterQuestions(system, situation), asked);
    return { Answers: [...early, ...later], Kinds: host.Answers };
}

/** The page of a real host with its questions. */
class QuestionPage {
    /** What the host is asked with. */
    private readonly _asked: IAsked;

    /** The way to the driver. */
    private readonly _link: IDriverLink;

    /** What the driver told at the start. */
    private readonly _start: IQuestionStart;

    /** The kinds of the answers so far. */
    private readonly _kinds = new Set<string>();

    /** The answers to the first questions. */
    private _early: readonly IAnswer[] = [];

    /** Takes the host, the way to the driver, what that told at the start and the notes about the page. */
    public constructor(host: IUIHost, link: IDriverLink, start: IQuestionStart, notes: PageNotes) {
        this._link = link;
        this._start = start;
        this._asked = AskedOf(RecordAnswers(host, kind => {
            this._kinds.add(kind);
        }), new RealHand(start, link), notes);
    }

    /** Has the browser remember both files for the next visit. */
    public async Keep(): Promise<void> {
        const { Files: files, Host: { GameFiles: keeper } } = this._asked;

        for (const name of ["Archive", "Mappings"] as const) {
            await keeper?.Keep(name, await files.At(_kept[name]));
        }

        await this._link.Send({ Kind: "Kept" });
    }

    /** Asks the first questions. */
    public async AskEarly(): Promise<void> {
        this._early = await AskAll(EarlyQuestions(), this._asked);
    }

    /**
     * Asks the host the other questions and the made-up host all, and hands the answers to the driver. Then closes the
     * window of a desktop app, which has to end the app.
     */
    public async Finish(situation: Situation): Promise<void> {
        const { System: system } = this._start;
        const later = await AskAll(LaterQuestions(system, situation), this._asked);
        await this._link.Send({
            Kind: "Answers", Real: { Answers: [...this._early, ...later], Kinds: [...this._kinds].sort() },
            MadeUp: await AskMadeUp(system, situation),
        });
        this._asked.Host.Window?.Close();
    }
}

/** Asks the first questions, and the others once the host goes on with its start. */
export const StartUI: UIStart = async host => {
    ReportErrors(host);
    const link = NewDriverLink();
    const notes = new PageNotes();
    const start = await link.Send({ Kind: "Begin" });

    if (!IsQuestionStart(start)) {
        throw new TypeError(`The driver told no start of the questions: ${JSON.stringify(start)}`);
    }

    const { Situation: situation } = start;
    const page = new QuestionPage(host, link, start, notes);

    if (situation === "VisitBefore") {
        await page.Keep();
        // The driver closes this page, in which .NET shall not start.
        return new Promise(() => undefined);
    }

    if (situation === "LostAnswer") {
        notes.LoseAnswer();
    }

    await page.AskEarly();
    setTimeout(() => {
        page.Finish(situation).catch((error: unknown) => {
            host.ReportError(String(error));
        });
    });
    return notes.Toasts;
};