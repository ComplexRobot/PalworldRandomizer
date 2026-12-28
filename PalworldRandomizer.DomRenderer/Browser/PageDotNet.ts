import { GameDataRequests } from "../Renderer/GameDataRequests.ts";
import type { IGameData } from "../UI/Host/IGameData.js";
import type { IDotNetStart } from "../UI/Host/IDotNetStart.js";
import { TextOf } from "../UI/Texts/Texts.ts";
import type { IToastCommands } from "../UI/Toasts/IToastCommands.ts";
import type { BrowserErrorLog } from "./BrowserErrorLog.ts";
import { StartFailureOf } from "./DotNetErrors.ts";
import { DotNetStart } from "./DotNetStart.ts";
import { GameDataCalls } from "./GameDataCalls.ts";
import type { ICallableRuntime } from "./ICallableRuntime.js";

/** Tells the user in a toast that stays that .NET has ended, and what to do. */
function ShowEnd(toasts: IToastCommands): void {
    toasts.Show({
        Title: texts => TextOf(texts, "ProgramFaultTitle"),
        Text: texts => TextOf(texts, "DotNetEndedText"),
        Important: true,
    });
}

/** The .NET of the page from its start to its end, as the UI follows it and hands it the game files. */
export class PageDotNet {
    /** The state of the start. */
    private readonly _start = new DotNetStart();

    /** The requests of the UI. */
    private readonly _requests: GameDataRequests<File>;

    /** The error log. */
    private readonly _errors: Pick<BrowserErrorLog, "AddError">;

    /** Takes the end of .NET, which at first is one of its start. Null once .NET has ended. */
    private _takeEnd: ((error: unknown) => void) | null;

    /** Takes the error log. */
    public constructor(errors: Pick<BrowserErrorLog, "AddError">) {
        this._errors = errors;
        this._requests = new GameDataRequests(error => {
            errors.AddError(error);
        });
        this._takeEnd = error => {
            this.Fail(error);
        };
    }

    /** The state of the start, for the UI. */
    public get Start(): IDotNetStart {
        return this._start;
    }

    /** The test and the loading of the game files, for the UI. The files wait until .NET takes them. */
    public get GameData(): IGameData {
        return this._requests;
    }

    /** Notes that .NET does not run, because it cannot, did not start or has ended. */
    public NoteStopped(): void {
        this._requests.NoteDotNet("Stopped");
    }

    /**
     * Logs the error, and tells the UI why .NET did not start. It can still run after an error that did not end it.
     */
    public Fail(error: unknown): void {
        this._errors.AddError(error);
        this._start.Fail(StartFailureOf(error));
        this.NoteStopped();
    }

    /**
     * Notes that .NET ended by the error, also while the runtime is created, because the creation then need not settle.
     * Does nothing for a further call about the same end.
     */
    public End(error: unknown): void {
        const takeEnd = this._takeEnd;
        this._takeEnd = null;
        takeEnd?.(error);
    }

    /**
     * Runs the main assembly of the created runtime and then hands it the requests of the UI. .NET takes no call before
     * its entry point has ended, because an earlier one can abort it. An end of .NET from then on gets a toast.
     */
    public async Connect(runtime: ICallableRuntime, toasts: IToastCommands): Promise<void> {
        await runtime.runMain();
        const program = await runtime.getAssemblyExports(runtime.getConfig().mainAssemblyName);
        const calls = program.PalworldRandomizer.Browser.GameDataCalls;
        await calls.Listen(state => {
            this._requests.Take(state);
        }, text => {
            this._errors.AddError(text);
        });
        this._takeEnd = error => {
            this._errors.AddError(error);
            this.NoteStopped();
            ShowEnd(toasts);
        };
        this._start.Run();
        this._requests.NoteDotNet(new GameDataCalls(calls, error => {
            this.End(error);
        }));
    }
}