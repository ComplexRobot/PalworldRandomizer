import type { FileChooser, Page } from "playwright-core";
import { ErrorLogKey } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts";
import { ErrorText } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorText.ts";
import type { Deed } from "./Deed.ts";
import { DragFiles, LeavePage } from "./DragFiles.ts";
import { ErrorEntries } from "./ErrorEntries.ts";
import type { IQuestionStart } from "./IQuestionStart.ts";
import type { IStartOutcome } from "./IStartOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";
import { PickDropped, ReplacePicker } from "./PickDropped.ts";
import { PointerPlace } from "./PointerPlace.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import { ReadMessage } from "./ReadMessage.ts";
import { StartRecord } from "./StartRecord.ts";
import { Within } from "./Within.ts";

/** The milliseconds after which a visit with all questions counts as stuck. */
const _visitLimit = 90_000;

/** One visit of the page. */
export class PageVisit {
    /** The page. */
    private readonly _page: Page;

    /** What the script of the questions gets at its start. */
    private readonly _start: IQuestionStart;

    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** What the page told so far. */
    private readonly _record = new StartRecord();

    /** Settles with the last message of the page, or fails when none can come any more. */
    private readonly _end = Promise.withResolvers<undefined>();

    /** What went wrong in the driver beside the messages of the page. */
    private readonly _late: string[] = [];

    /** The errors in the console of the page. */
    private readonly _errors: string[] = [];

    /** What the user chooses in each coming dialog, or null for one that the user cancels. */
    private readonly _plans: (string | null)[] = [];

    /** Takes the page, what its script gets and the files of the questions. */
    public constructor(page: Page, start: IQuestionStart, files: QuestionFiles) {
        this._page = page;
        this._start = start;
        this._files = files;
    }

    /** Opens the address, does what the page asks for, and settles after its last message. */
    public async Run(address: string): Promise<IStartOutcome> {
        this.Listen();
        await Within("the preparation of the page", this.Prepare());
        const problem = await Within("the questions", Promise.all([
            this._end.promise, Within("the load of the page", this._page.goto(address, { waitUntil: "commit" })),
        ]), _visitLimit).then(() => null, (error: unknown) =>
            [ErrorText(error), "The errors in the console of the page:", ...this._errors].join("\n"));
        const entries = await this.ReadLog().catch((error: unknown) => {
            this._late.push(`The error log cannot be read: ${ErrorText(error)}`);
            return [];
        });
        return this._record.Outcome(problem, this._late, entries);
    }

    /** Follows the errors, the dialogs and the end of the page, which can crash alone or go with its browser. */
    private Listen(): void {
        this._page.on("console", message => {
            if (message.type() === "error") {
                this._errors.push(message.text());
            }
        });
        this._page.on("pageerror", error => {
            this._errors.push(String(error));
        });
        this._page.on("crash", () => {
            this._end.reject(new Error("The page crashed."));
        });
        this._page.on("close", () => {
            this._end.reject(new Error("The page closed before its last message."));
        });
        this._page.on("filechooser", dialog => {
            this.AnswerDialog(dialog).catch((error: unknown) => {
                this._late.push(`A dialog failed: ${ErrorText(error)}`);
            });
        });
    }

    /** Gives the script of the page its start and its way to this driver, before the page loads. */
    private async Prepare(): Promise<void> {
        await this._page.addInitScript(start => {
            Reflect.set(window, "QuestionStart", start);
        }, this._start);
        await ReplacePicker(this._page);
        await this._page.exposeFunction("SendToDriver", (message: unknown) => this.AnswerTo(ReadMessage(message)));
    }

    /** The entries of the error log, which the browser holds for the page. */
    private async ReadLog(): Promise<readonly string[]> {
        const log = await Within("the read of the error log",
            this._page.evaluate(key => localStorage.getItem(key) ?? "", ErrorLogKey));
        return ErrorEntries(log);
    }

    /** Does what the message asks for and gives the reply. */
    private async AnswerTo(message: PageMessage): Promise<unknown> {
        switch (message.Kind) {
            case "Do":
                await Within(`the deed ${message.Deed.Kind}`, this.Do(message.Deed));
                return true;
            case "ReadLog":
                return this.ReadLog();
            case "Answered":
                this._record.Note(message);
                return true;
            case "End":
            case "Kept":
                this._record.Note(message);
                this._end.resolve(undefined);
                return true;
            case "Begin":
            case "ReadOpenedPage":
            case "ReadTitle":
                throw new Error(`The page of a browser does not send ${message.Kind}.`);
        }
    }

    /** Does the deed. */
    private async Do(deed: Deed): Promise<void> {
        switch (deed.Kind) {
            case "Replace":
                this._files.Replace(deed.File);
                break;
            case "Remove":
                this._files.Remove(deed.File);
                break;
            case "Drag":
            case "Drop":
                await DragFiles(this._page, this._start.System, deed.Files.map(name => this._files.PathOf(name)),
                    deed.Kind === "Drop");
                break;
            case "Leave":
                await LeavePage(this._page);
                break;
            case "PlanDialog":
                // A page opens a dialog only after a click.
                this._plans.push(deed.File);
                await this._page.mouse.click(PointerPlace.Left, PointerPlace.Top);
                break;
            case "PickDropped":
                await PickDropped(this._page);
                break;
            case "SetAccess":
            case "LockIcon":
            case "EndDotNet":
                throw new Error(`The driver of the browsers cannot do ${deed.Kind}.`);
        }
    }

    /** Chooses the planned file in the dialog, or cancels it. */
    private async AnswerDialog(dialog: FileChooser): Promise<void> {
        const name = this._plans.shift();

        if (name === undefined) {
            throw new Error("The page opened a dialog that no question planned.");
        }

        await Within("the answer to a dialog", name === null
            ? dialog.element().evaluate(input => {
                input.dispatchEvent(new Event("cancel"));
            }) : dialog.setFiles(this._files.PathOf(name)));
    }
}