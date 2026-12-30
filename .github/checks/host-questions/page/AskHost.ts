// Takes the place of UI/StartUI.tsx in the page of a host. It draws no UI and asks the host for each thing that the UI
// asks a host for. It asks the made-up host each question right after the real one, in the same page, and hands both
// answers to the driver before the next question, so that a start that breaks off loses none.
import { ErrorText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import { GameFileNames } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import type { IUIHost } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import type { UIStart } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/UIStart.js";
import type { MadeUpHost } from "../../made-up-host/MadeUpHost.ts";
import { RecordAnswers } from "../../made-up-host/RecordAnswers.ts";
import { type IQuestionStart, IsQuestionStart } from "../IQuestionStart.ts";
import { KeptFileNames } from "../QuestionFileNames.ts";
import type { Situation } from "../Situation.ts";
import { AskPair } from "./AskPair.ts";
import { NewDriverLink } from "./DriverLinks.ts";
import { FileSource } from "./FileSource.ts";
import type { IAsked } from "./IAsked.ts";
import type { IDriverLink } from "./IDriverLink.ts";
import type { IHand } from "./IHand.ts";
import type { IQuestion } from "./IQuestion.ts";
import { MadeUpHand, NewQuestionHost, StartDotNet } from "./MadeUpHand.ts";
import { PageNotes } from "./PageNotes.ts";
import { EarlyQuestions, LaterQuestions } from "./QuestionsFor.ts";
import { RealHand } from "./RealHand.ts";

export { PageTexts } from "../../../../PalworldRandomizer.DomRenderer/UI/Languages/PageTexts.ts";

/** What a question gets for the host, with what the real one alone has: the notes about its page and its driver. */
function AskedOf(host: IUIHost, hand: IHand, notes: PageNotes | null, link: IDriverLink | null): IAsked {
    return { Host: host, Hand: hand, Files: new FileSource(host, hand), Notes: notes, Link: link, Left: new Map() };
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

/** The questions of one start in the page of a real host. */
class QuestionPage {
    /** What the real host is asked with. */
    private readonly _real: IAsked;

    /** The made-up host. */
    private readonly _madeUpHost: MadeUpHost;

    /** What the made-up host is asked with. */
    private readonly _madeUp: IAsked;

    /** The way to the driver. */
    private readonly _link: IDriverLink;

    /** What the start meets. */
    private readonly _situation: Situation;

    /** The kinds of the answers of the real host so far. */
    private readonly _kinds = new Set<string>();

    /** The questions that no host got yet, in their order. */
    private _open: readonly IQuestion[];

    /** Takes the host, the way to the driver, what that told at the start, what the start meets and the notes. */
    public constructor(host: IUIHost, link: IDriverLink, start: IQuestionStart, situation: Situation,
        notes: PageNotes) {
        const { System: system } = start;
        this._link = link;
        this._situation = situation;
        this._real = AskedOf(RecordAnswers(host, kind => {
            this._kinds.add(kind);
        }), new RealHand(start, link), notes, link);
        this._madeUpHost = NewQuestionHost(system, situation);
        this._madeUp = AskedOf(this._madeUpHost.UI, new MadeUpHand(system, this._madeUpHost), null, null);
        this._open = [...EarlyQuestions(), ...LaterQuestions(system, situation)];
    }

    /** Asks the questions that come before the host goes on with its start. */
    public AskEarly(): Promise<void> {
        return this.Ask(EarlyQuestions().length);
    }

    /** Asks the other questions and tells the driver the end. Then closes the window, which has to end the app. */
    public async Finish(): Promise<void> {
        StartDotNet(this._madeUpHost, this._situation);
        await this.Ask(this._open.length);
        await this._link.Send({ Kind: "End", Kinds: [...this._kinds].sort() });
        this._real.Host.Window?.Close();
    }

    /**
     * Asks both hosts the next questions, as many as the count says. Leaves all others out after one that the real host
     * let wait for its whole time, because a host in which something hangs lets each later one wait too.
     */
    private async Ask(count: number): Promise<void> {
        const asked = this._open.slice(0, count);
        this._open = this._open.slice(asked.length);

        for (const [place, question] of asked.entries()) {
            const pair = await AskPair(question, this._real, this._madeUp);
            const next = asked[place + 1] ?? this._open[0];
            await this._link.Send({ Kind: "Answered", Pair: pair, Next: next?.Name ?? null });

            if (pair.Real.Failure !== null && pair.Real.Milliseconds >= pair.Real.Limit) {
                this._open = [];
                return;
            }
        }
    }
}

/** Has the browser remember both files for the next visit. */
async function KeepFiles(host: IUIHost, link: IDriverLink, start: IQuestionStart): Promise<void> {
    const files = new FileSource(host, new RealHand(start, link));

    for (const name of GameFileNames) {
        await host.GameFiles?.Keep(name, await files.At(KeptFileNames[name]));
    }

    await link.Send({ Kind: "Kept" });
}

/** Asks the first questions, and the others once the host goes on with its start. */
export const StartUI: UIStart = async host => {
    ReportErrors(host);
    const link = NewDriverLink();
    const notes = new PageNotes();
    const start = await link.Start();

    if (!IsQuestionStart(start)) {
        throw new TypeError(`The driver told no start of the questions: ${JSON.stringify(start)}`);
    }

    const { Situation: situation } = start;

    if (situation === "VisitBefore") {
        await KeepFiles(host, link, start);
        // The driver closes this page, in which .NET shall not start.
        return new Promise(() => undefined);
    }

    if (situation === "LostAnswer") {
        notes.LoseAnswer();
    }

    const page = new QuestionPage(host, link, start, situation, notes);
    await page.AskEarly();
    setTimeout(() => {
        page.Finish().catch((error: unknown) => {
            host.ReportError(ErrorText(error));
        });
    });
    return notes.Toasts;
};