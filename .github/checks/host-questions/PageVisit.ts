import type { FileChooser, Page } from "playwright-core";
import { ErrorLogKey } from "../../../PalworldRandomizer.DomRenderer/Renderer/ErrorLogKey.ts";
import type { Deed } from "./Deed.ts";
import { ErrorEntries } from "./ErrorEntries.ts";
import type { IQuestionStart } from "./IQuestionStart.ts";
import type { IVisitOutcome } from "./IVisitOutcome.ts";
import type { PageMessage } from "./PageMessage.ts";
import type { QuestionFiles } from "./QuestionFiles.ts";
import { TextOfError } from "./TextOfError.ts";

/** The milliseconds after which a visit with all questions counts as stuck. */
const _visitLimit = 120_000;

/** The place of the pointer. */
const _place = { Left: 200, Top: 200 } as const;

/** The dialog that the page opens, by the name of the event of Playwright. */
const _dialog = "filechooser";

/** One visit of the page. */
export class PageVisit {
    /** The page. */
    private readonly _page: Page;

    /** What the script of the questions gets at its start. */
    private readonly _start: IQuestionStart;

    /** The files of the questions. */
    private readonly _files: QuestionFiles;

    /** Settles with the last message of the page. */
    private readonly _end = Promise.withResolvers<PageMessage>();

    /** What went wrong in the driver beside the messages of the page. */
    private readonly _late: string[] = [];

    /** Takes the page, what its script gets and the files of the questions. */
    public constructor(page: Page, start: IQuestionStart, files: QuestionFiles) {
        this._page = page;
        this._start = start;
        this._files = files;
    }

    /** Opens the address, does what the page asks for, and settles with its last message once the page has closed. */
    public async Run(address: string): Promise<IVisitOutcome> {
        const errors: string[] = [];
        const stop = setTimeout(() => {
            this._end.reject(new Error(`The page had not all answers in time. Its errors:\n${errors.join("\n")}`));
        }, _visitLimit);
        this._page.on("console", message => {
            if (message.type() === "error") {
                errors.push(message.text());
            }
        });
        this._page.on("pageerror", error => {
            errors.push(String(error));
        });
        await this._page.exposeFunction("SendToDriver", (message: PageMessage) => this.AnswerTo(message));

        try {
            const end = Promise.all([this._end.promise, this._page.goto(address, { waitUntil: "commit" })]);
            const last = await end.then(([message]) => message, TextOfError);
            return { Last: last, Entries: await this.ReadLog(), Late: this._late };
        } finally {
            clearTimeout(stop);
            await this._page.close();
        }
    }

    /** The entries of the error log, which the browser holds for the page. */
    private async ReadLog(): Promise<readonly string[]> {
        return ErrorEntries(await this._page.evaluate(key => localStorage.getItem(key) ?? "", ErrorLogKey));
    }

    /** Does what the message asks for and gives the reply. */
    private async AnswerTo(message: PageMessage): Promise<unknown> {
        switch (message.Kind) {
            case "Begin":
                return this._start;
            case "Do":
                await this.Do(message.Deed);
                return true;
            case "ReadLog":
                return this.ReadLog();
            case "Kept":
            case "Answers":
                this._end.resolve(message);
                return true;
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
                await this.Drag(deed.Files.map(name => this._files.PathOf(name)), deed.Kind === "Drop");
                break;
            case "Leave":
                await this._page.evaluate(({ Left: left, Top: top }) => {
                    const data = new DataTransfer();
                    data.items.add(new File([], "Dragged"));
                    document.elementFromPoint(left, top)?.dispatchEvent(
                        new DragEvent("dragleave", { bubbles: true, dataTransfer: data }));
                }, _place);
                break;
            case "PlanDialog":
                await this.PlanDialog(deed.File);
                break;
            case "SetAccess":
            case "LockIcon":
            case "EndDotNet":
                throw new Error(`The driver of the browsers cannot do ${deed.Kind}.`);
        }
    }

    /** Drags the files over the page, and drops them there if isDrop. */
    private async Drag(files: readonly string[], isDrop: boolean): Promise<void> {
        if (this._start.System === "Chromium") {
            const link = await this._page.context().newCDPSession(this._page);

            for (const type of ["dragEnter", "dragOver", isDrop ? "drop" : "dragCancel"] as const) {
                await link.send("Input.dispatchDragEvent", {
                    type, x: _place.Left, y: _place.Top,
                    data: { items: [], files: [...files], dragOperationsMask: 1 },
                });
            }

            await link.detach();
        } else {
            await this.DragInPage(files, isDrop);
        }
    }

    /**
     * Sends the page the events of a drag. Playwright gives a page of Firefox and WebKit no files in a drag, but in an
     * input, from which the events take them. They are files of the disk, as those of a user.
     */
    private async DragInPage(files: readonly string[], isDrop: boolean): Promise<void> {
        const input = await this._page.evaluateHandle(() => {
            const element = document.createElement("input");
            element.type = "file";
            element.multiple = true;
            return element;
        });
        await input.setInputFiles([...files]);
        await input.evaluate((element, [{ Left: left, Top: top }, types]) => {
            const data = new DataTransfer();
            Array.from(element.files ?? []).forEach(file => {
                data.items.add(file);
            });
            types.forEach(type => {
                document.elementFromPoint(left, top)?.dispatchEvent(new DragEvent(type,
                    { bubbles: true, cancelable: true, clientX: left, clientY: top, dataTransfer: data }));
            });
        }, [_place, ["dragenter", "dragover", ...isDrop ? ["drop"] : []]] as const);
    }

    /** Chooses the file in the next dialog or cancels it, and clicks, because a page opens a dialog only after that. */
    private async PlanDialog(name: string | null): Promise<void> {
        this._page.once(_dialog, (dialog: FileChooser) => {
            const answer = name === null
                ? dialog.element().evaluate(input => input.dispatchEvent(new Event("cancel")))
                : dialog.setFiles(this._files.PathOf(name));
            answer.catch((error: unknown) => {
                this._late.push(`The planned dialog failed: ${TextOfError(error)}`);
            });
        });
        await this._page.mouse.click(_place.Left, _place.Top);
    }
}