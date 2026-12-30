import { GameFileNames } from "../../../../PalworldRandomizer.DomRenderer/UI/GameFiles/GameFileNames.ts";
import type { IGameFile } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameFiles } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFiles.js";
import { IsObject } from "../../made-up-host/IsObject.ts";
import type { MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import { NameAtEnd } from "../../made-up-host/NameAtEnd.ts";
import { FileNames } from "../QuestionFileNames.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { AnswerOf, Until } from "./Waiting.ts";

/** The milliseconds after which an answer about a file is late. */
const _limit = 3000;

/** Asks for something of the choice of the files, or answers null where the host has none. */
function AboutFiles(name: string, ask: (files: IGameFiles, asked: IAsked) => Promise<unknown>): IQuestion {
    return {
        Name: `GameFiles: ${name}`,
        Limit: _limit,

        /** Asks. */
        async Ask(asked) {
            return asked.Host.GameFiles === null ? null : ask(asked.Host.GameFiles, asked);
        },
    };
}

/** The last part of the text of the file, without the folder that differs between the hosts. */
function NameOf(file: IGameFile | null): string | null {
    return file === null ? null : NameAtEnd(file.Text);
}

/** What the user reads about the file, and whether an error for the log comes with it. */
async function ObstacleOf(files: IGameFiles, file: IGameFile | null): Promise<unknown> {
    if (file === null) {
        return "no file";
    }

    const answer = await AnswerOf(() => files.Check(file));
    return IsObject(answer) ? [answer.Obstacle, answer.Error instanceof Error] : answer;
}

/** The questions about files that lie still. */
function CheckQuestions(): readonly IQuestion[] {
    return [
        AboutFiles("what the host offers", files => Promise.resolve([
            files.HasAllFilesChoice, files.ChooseUnkept === null, files.FileAt === null, files.AskPermission === null,
        ])),
        AboutFiles("a path in quotation marks", files =>
            Promise.resolve(files.FileAt?.("\"/one/two.pak\"").Text ?? null)),
        AboutFiles("whether the app can open a file, a folder and one that the system refuses",
            async (files, { Files: source }) => {
                const names = [FileNames.Other, FileNames.Folder, FileNames.Locked];
                const answers: unknown[] = [];

                for (const name of names) {
                    answers.push(await ObstacleOf(files, await source.At(name)));
                }

                return answers;
            }),
        AboutFiles("whether the app can open a path without a file and an empty one", async files => {
            const answers: unknown[] = [];

            for (const path of ["/none/none.pak", ""]) {
                answers.push(await ObstacleOf(files, files.FileAt?.(path) ?? null));
            }

            return answers;
        }),
    ];
}

/** The questions about a file that another program changes or removes after the choice. */
function LateQuestions(): readonly IQuestion[] {
    return (["Replace", "Remove"] as const).map(kind => AboutFiles(`a chosen file after ${kind}`,
        async (files, { Files: source, Hand: hand }) => {
            const name = FileNames[kind];
            const file = await source.At(name);
            const before = await ObstacleOf(files, file);
            await hand.Do({ Kind: kind, File: name });
            return [before, await ObstacleOf(files, file)];
        }));
}

/** The question about a file that is gone before the host looks at it for the first time. */
function UnseenQuestion(): IQuestion {
    return AboutFiles("a chosen file that is gone before the first look",
        async (files, { Files: source, Hand: hand }) => {
            const file = await source.At(FileNames.Unseen);
            await hand.Do({ Kind: "Remove", File: FileNames.Unseen });
            return ObstacleOf(files, file);
        });
}

/** The questions about the files that the host keeps for the next session. */
function KeepQuestions(): readonly IQuestion[] {
    return [
        AboutFiles("a new file kept for the next session, and none", async (files, { Files: source }) => {
            const before = await files.ReadKept("Archive");
            const isKept = await files.Keep("Archive", await source.At(FileNames.Other));
            const kept = NameOf(await files.ReadKept("Archive"));
            const isNoneKept = await files.Keep("Archive", null);
            const none = await files.ReadKept("Archive");
            await files.Keep("Archive", before);
            return [isKept, kept, isNoneKept, none];
        }),
        AboutFiles("a kept file among the settings", async (files, { Files: source, Host: host }) => {
            await files.Keep("Archive", await source.At(FileNames.Archive));
            const text = await host.Settings?.Read() ?? null;
            return text === null ? null : [text.includes(FileNames.Archive), text.includes(FileNames.Mappings)];
        }),
        AboutFiles("a folder and a refused file kept for the next session", async (files, { Files: source }) => {
            const before = await files.ReadKept("Mappings");
            const answers: unknown[] = [];

            for (const name of [FileNames.Folder, FileNames.Locked]) {
                answers.push(await files.Keep("Mappings", await source.At(name)));
            }

            await files.Keep("Mappings", before);
            return answers;
        }),
    ];
}

/** The questions about the dialogs. */
function DialogQuestions(): readonly IQuestion[] {
    return [
        ...[FileNames.Other, null].map(planned => AboutFiles(`the ordinary dialog with ${planned ?? "no choice"}`,
            async (files, { Hand: hand }) => {
                if (!await hand.Do({ Kind: "PlanDialog", File: planned })) {
                    return null;
                }

                return NameOf(await (files.ChooseUnkept?.("Archive") ?? files.Choose("Archive", false)));
            })),
        AboutFiles("a second dialog while the first one is open", async (files, { Hand: hand }) => {
            // Firefox and Safari alone open the second one too, for which the user cannot click in the page then.
            if (files.AskPermission === null || !await hand.Do({ Kind: "PlanDialog", File: null })) {
                return null;
            }

            const [first, second] = [files.Choose("Archive", false), files.Choose("Archive", false)];
            const next = await Promise.race([first.then(() => "the first"), second.then(() => "the second")]);
            return [next, NameOf(await first), NameOf(await second)];
        }),
        AboutFiles("the first dialog with no choice", async (files, { Hand: hand }) =>
            await hand.Do({ Kind: "PlanDialog", File: null }) ? NameOf(await files.Choose("Archive", false)) : null),
        AboutFiles("the first dialog with a file that Chromium remembers", async (files, asked) => {
            // The other browsers have the ordinary dialog alone, and no program chooses a file in one of the system.
            if (files.AskPermission === null) {
                return null;
            }

            await asked.Files.At(FileNames.Other);
            await asked.Hand.Do({ Kind: "PickDropped", File: FileNames.Other });
            const before = await files.ReadKept("Archive");
            const file = await files.Choose("Archive", false);
            const isKept = file !== null && await files.Keep("Archive", file);
            await files.Keep("Archive", before);
            return [NameOf(file), await ObstacleOf(files, file), isKept];
        }),
    ];
}

/**
 * The question about the permission for the files of the session before without a click, for which the browser does not
 * ask. It has to come before every message to the driver, because Playwright's reply counts as a click for the browser.
 */
export function UnclickedPermissionQuestion(): IQuestion {
    return AboutFiles("the permission to read the files of the session before, without a click", async files => {
        const kept = await Promise.all(GameFileNames.map(name => files.ReadKept(name)));
        const known = kept.filter(file => file !== null);
        const answer = await AnswerOf(() => files.AskPermission?.(known));
        return [answer === undefined, await Promise.all(known.map(file => ObstacleOf(files, file)))];
    });
}

/** The question about the permission for a file that the page may read already, for which the browser asks nobody. */
function PermissionQuestion(): IQuestion {
    return AboutFiles("the permission to read a dropped file", async (files, { Files: source }) => {
        const file = await source.At(FileNames.Other);
        const given = file === null ? null : await files.AskPermission?.([file]);
        return [given === undefined, await ObstacleOf(files, file)];
    });
}

/** The question about the steps of a drag that drops nothing. */
function DragQuestion(): IQuestion {
    return AboutFiles("a drag over the page, and off it", async (...[, { Files: source, Hand: hand }]) => {
        const before = source.Steps.length;
        await hand.Do({ Kind: "Drag", Files: [FileNames.Other] });
        await Until("the first step of the drag", () => source.Steps.length > before);
        await hand.Do({ Kind: "Leave" });
        await Until("the end of the drag", () => source.Steps.at(-1)?.Kind === "Left");
        return [...new Set(source.Steps.slice(before).map(step => step.Kind))];
    });
}

/** What the page answered the move of the drag, which decides about the drop: a copy, or none. */
function EffectOf(move: DragEvent): string {
    return move.defaultPrevented ? move.dataTransfer?.dropEffect ?? "copy" : "none";
}

/**
 * The questions whether the host hands the answer of the UI at the place of the pointer to the program with the files,
 * where that waits for one. On Windows and macOS, Tauri takes the drop itself. Chromium on Linux gets a copy in both
 * cases, because the program there would drop nothing after a refusal.
 */
function DropAnswerQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return system === "Windows" || system === "Mac" ? [] : [true, false].map(takesFiles => ({
        ...AboutFiles(`the answer to a drag over a place that ${takesFiles ? "takes" : "refuses"} files`,
            async (...[, { Files: source, Hand: hand }]) => {
                const effects: string[] = [];
                const end = new AbortController();
                addEventListener("dragover", move => {
                    effects.push(EffectOf(move));
                }, { signal: end.signal });
                source.SetTakes(takesFiles);
                await hand.Do({ Kind: "Drag", Files: [FileNames.Other] });
                await Until("a move of the drag", () => effects.length > 0);
                await hand.Do({ Kind: "Leave" });
                source.SetTakes(true);
                end.abort();
                return effects.at(-1);
            }),
        Expected: takesFiles || system === "Chromium" ? "copy" : "none",
    }));
}

/** The question about the files that a start finds. */
export function KeptFilesQuestion(): IQuestion {
    return AboutFiles("the files of the session before", async files => {
        const kept = await Promise.all(GameFileNames.map(name => files.ReadKept(name)));
        return Promise.all(kept.map(async file => [NameOf(file), await ObstacleOf(files, file)]));
    });
}

/** The questions about the choice of the game files. */
export function FileQuestions(system: MadeUpSystem): readonly IQuestion[] {
    return [
        ...CheckQuestions(),
        ...LateQuestions(),
        UnseenQuestion(),
        ...KeepQuestions(),
        ...DialogQuestions(),
        PermissionQuestion(),
        DragQuestion(),
        ...DropAnswerQuestions(system),
        AboutFiles("a drop of a file and a folder", async (...[, { Files: source }]) =>
            (await source.Drop([FileNames.Other, FileNames.Folder])).map(NameOf)),
    ];
}