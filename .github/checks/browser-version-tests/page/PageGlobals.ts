import type { Toast } from "../driver/Toast.ts";
import type { IDotNetCalls } from "./IDotNetCalls.ts";
import type { IIconGate } from "./IIconGate.ts";
import type { ILoadCheck } from "./ILoadCheck.ts";
import type { IRuntimeList } from "./IRuntimeList.js";
import type { IToldGame } from "./IToldGame.ts";
import type { IToldTexts } from "./IToldTexts.ts";
import type { IWorkerMessages } from "./IWorkerMessages.ts";
import type { PageNames } from "./PageNames.ts";

declare global {
    /** What the changes of the page keep in it. */
    interface Window {
        /**
         * Hands act the calls of the method of the owner, each with the method itself, bound to its object, with what
         * it was given and with the object.
         */
        Wrap: <Name extends string, Given extends unknown[], Result>(
            owner: Record<Name, (...given: Given) => Result>, name: Name,
            act: (method: (...given: Given) => Result, given: Given, self: unknown) => Result) => void;

        /** Reads what Setup says about the game files, if it is open. */
        FilesStatus: () => string | undefined;

        /** Reads the title and the text of the toast. */
        ToastOf: (toast: Element) => Toast;

        /** The names that a test and its code in the page both need. */
        PageNames: typeof PageNames;

        /** The runtimes of .NET. */
        getDotnetRuntime?: IRuntimeList;

        /** Lets the milliseconds pass for the timers that HoldTimers keeps. */
        PassTime: (milliseconds: number) => void;

        /** How many blocks of the memory of .NET the test took. */
        TakenBlocks: number;

        /** What Setup and the toasts told. */
        ToldTexts: IToldTexts;

        /** The calls of .NET, once its entry point has ended. */
        StartedDotNet?: Promise<IDotNetCalls>;

        /** The time of the page at which the splash closed. */
        SplashClosed?: number;

        /** Each game that .NET told. */
        ToldGames: IToldGame[];

        /** What the page posted to the workers of .NET. */
        WorkerMessages: IWorkerMessages;

        /** Holds back the database of the icons. */
        IconGate: IIconGate;

        /** How often the browser refused a database. */
        RefusedDatabases: number;

        /** What a test of the calls of .NET keeps. */
        LoadCheck: ILoadCheck;

        /** The files for which AskForFiles asked the user, in their order. */
        AskedFiles: string[];

        /** Whether the page had the runtime of .NET at the planted end of its start. */
        HadRuntime?: boolean;
    }
}