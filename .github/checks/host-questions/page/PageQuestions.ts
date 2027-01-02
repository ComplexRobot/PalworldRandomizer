import { invoke } from "@tauri-apps/api/core";
import { BaseDirectory } from "@tauri-apps/plugin-fs";
import { DotNetVersion } from "../../../../PalworldRandomizer.DomRenderer/Tauri/DotNetVersion.ts";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import type { IQuestion } from "./IQuestion.ts";
import { PalIcon } from "./QuestionGame.ts";
import { Comes, Pause } from "./Waiting.ts";

/** The milliseconds after which one of these answers is late. */
const _limit = 5000;

/** The most milliseconds of the wait for the reports about blocked code. */
const _mostWait = 3000;

/** The milliseconds in which the web view can still report code that it blocked. */
const _lateReports = 200;

/** The milliseconds after which the host tells the user that the app does not respond, less one second. */
const _answerLimit = 9000;

/** The font of the UI, which this page without a UI loads only for a question. */
const _font = "16px Inter";

/** The file with the licenses, which Settings shows. */
const _licenses = "Assets/Notices.txt";

/** An icon that the app saved from the made-up game files. */
const _icon = "Images/PalIcon/T_MadeUpPal.png";

/**
 * What the page may not do in the data folder: a command of Tauri with the path that it gets. The page may use each
 * command, but not at that path.
 */
const _forbidden: readonly (readonly [string, string])[] = [
    ["read_file", "Logs/errors.log"], ["read_file", "Images/draft.txt"], ["read_text_file", _icon], ["open", _icon],
    ["read_dir", "Images"], ["exists", _icon], ["stat", _icon], ["mkdir", "Images/New"], ["remove", _icon],
];

/** The text by which Tauri tells a path that it refuses from every other error. */
const _refusal = "forbidden path";

/** What the policy blocks of what PlantCode adds: each directive with the kind of the address, in their order. */
const _blocked: readonly string[] =
    ["img-src data", "script-src eval", "script-src-attr inline", "script-src-elem data", "script-src-elem inline"];

/** Adds code to the page as an element, as an address and as a handler in markup, and a picture in an address. */
function PlantCode(): void {
    const element = document.createElement("script");
    element.textContent = "document.documentElement.dataset.ran = 'element'";
    const address = document.createElement("script");
    address.src = "data:text/javascript,document.documentElement.dataset.ran='address'";
    const broken = document.createElement("img");
    broken.setAttribute("onerror", "document.documentElement.dataset.ran = 'handler'");
    broken.src = "none";
    const picture = document.createElement("img");
    picture.src = "data:image/gif;base64,R0lGODlhAQABAAAAACw=";
    document.body.append(element, address, broken, picture);
}

/** Whether the page refuses to run a text as code. */
function RefusesEval(): boolean {
    const run: unknown = Reflect.get(globalThis, "eval");

    try {
        return typeof run !== "function" || Reflect.apply(run, undefined, ["1"]) !== 1;
    } catch (error: unknown) {
        if (error instanceof EvalError) {
            return true;
        }

        throw error;
    }
}

/** Whether the page loaded each style sheet and the picture that it names itself. */
function HasLoadedItsFiles(): boolean {
    const sheets = [...document.querySelectorAll<HTMLLinkElement>("link[rel=stylesheet]")];
    const picture = document.querySelector<HTMLImageElement>(".splash img");
    return sheets.length > 0 && sheets.every(link => link.sheet !== null) && (picture?.naturalWidth ?? 0) > 0;
}

/** What the host says to the command at the path of the data folder. */
async function TryForbidden(command: string, path: string): Promise<string> {
    try {
        await invoke(`plugin:fs|${command}`, { path, options: { baseDir: BaseDirectory.AppLocalData } });
        return `${command} ${path} is permitted`;
    } catch (error: unknown) {
        return `${command} ${path} ${String(error).includes(_refusal) ? "is refused" : `fails: ${String(error)}`}`;
    }
}

/**
 * The questions about what the page of the desktop app may do on the system. They need the icons that a loading saved.
 */
export function PageQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return [
        {
            Name: "Page: the policy blocks each script that comes into the page as text, and nothing of the app",
            Limit: _limit,
            Expected: {
                Blocked: _blocked, RefusesEval: true, Ran: null, HasItsFiles: true, HasFont: true, HasLicenses: true,
            },

            /** Plants the code after the page has loaded its own files. */
            async Ask({ Notes: notes }) {
                const hasLoaded = await Comes(HasLoadedItsFiles, _mostWait);
                const fonts = await document.fonts.load(_font);
                const licenses = await fetch(_licenses);
                PlantCode();
                const isRefused = RefusesEval();
                // Ends in time for an answer that shows what the policy blocked when a report stays out.
                await Comes(() => (notes?.Blocked.length ?? 0) >= _blocked.length, _mostWait);
                await Pause(_lateReports);
                return {
                    Blocked: notes?.Blocked, RefusesEval: isRefused, Ran: document.documentElement.dataset.ran ?? null,
                    HasItsFiles: hasLoaded, HasFont: fonts.length > 0, HasLicenses: licenses.ok,
                };
            },
        },
        {
            Name: "Page: a saved icon as the picture of an element",
            Limit: _limit,
            Expected: true,

            /** Shows the icon as the UI does. */
            async Ask({ Host: { Icons: icons } }) {
                const picture = document.createElement("img");
                picture.src = URL.createObjectURL(await icons.Read(PalIcon(system)) ?? new Blob());
                await picture.decode();
                return picture.naturalWidth > 0;
            },
        },
        {
            Name: "Page: the icons and the error log in the data folder give the page nothing else",
            Limit: _limit,
            Expected: _forbidden.map(([command, path]) => `${command} ${path} is refused`),
            Ask: () => Promise.all(_forbidden.map(([command, path]) => TryForbidden(command, path))),
        },
    ];
}

/** The question whether the host asks again before it tells the user that the app does not respond. */
export function LostAnswerQuestion(): IQuestion {
    return {
        Name: "Page: the host asks again after a lost answer",
        Limit: _answerLimit,
        Expected: true,

        /** Waits for the answer after the lost one. */
        Ask({ Notes: notes }) {
            return Comes(() => notes?.HasAnsweredAgain === true, _answerLimit);
        },
    };
}

/** The question about Microsoft's page, for which a program of the driver stands in on Linux alone. */
export function OpenedPageQuestion(): IQuestion {
    return {
        Name: "DotNet: the page that opens for the download",
        Limit: _limit,
        Expected: `https://dotnet.microsoft.com/download/dotnet/${DotNetVersion}`,

        /** Has the app open the page. */
        async Ask({ Host: { DotNet: setup }, Link: link }) {
            let opened: unknown = null;

            if (setup !== null && typeof setup !== "string") {
                setup.OpenDownloadPage();
            }

            await Comes(async () => {
                opened = await link?.Send({ Kind: "ReadOpenedPage" });
                return opened !== "";
            }, _mostWait);
            return opened;
        },
    };
}