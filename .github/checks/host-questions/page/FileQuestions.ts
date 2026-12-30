import type { GameFileName } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameFileName.js";
import type { IGameFile } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameFiles } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFiles.js";
import { IsObject } from "../IsObject.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { AnswerOf, Until } from "./Waiting.ts";

/** The milliseconds after which an answer about a file is late. */
const _limit = 3000;

/** The names of the game files, by which the host keeps them. */
const _names: readonly GameFileName[] = ["Archive", "Mappings"];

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
    return file === null ? null : file.Text.replace(/^.*[\\/]/, "");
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
                const names = ["Other.pak", "Folder.pak", "Locked.pak"];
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
            const name = `${kind}.pak`;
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
            const file = await source.At("Unseen.pak");
            await hand.Do({ Kind: "Remove", File: "Unseen.pak" });
            return ObstacleOf(files, file);
        });
}

/** The questions about the files that the host keeps for the next session. */
function KeepQuestions(): readonly IQuestion[] {
    return [
        AboutFiles("a new file kept for the next session, and none", async (files, { Files: source }) => {
            const before = await files.ReadKept("Archive");
            const isKept = await files.Keep("Archive", await source.At("Other.pak"));
            const kept = NameOf(await files.ReadKept("Archive"));
            const isNoneKept = await files.Keep("Archive", null);
            const none = await files.ReadKept("Archive");
            await files.Keep("Archive", before);
            return [isKept, kept, isNoneKept, none];
        }),
        AboutFiles("a kept file among the settings", async (files, { Files: source, Host: host }) => {
            await files.Keep("Archive", await source.At("Archive.pak"));
            const text = await host.Settings?.Read() ?? null;
            return text === null ? null : [text.includes("Archive.pak"), text.includes("Mappings.usmap")];
        }),
        AboutFiles("a folder and a refused file kept for the next session", async (files, { Files: source }) => {
            const before = await files.ReadKept("Mappings");
            const answers: unknown[] = [];

            for (const name of ["Folder.pak", "Locked.pak"]) {
                answers.push(await files.Keep("Mappings", await source.At(name)));
            }

            await files.Keep("Mappings", before);
            return answers;
        }),
    ];
}

/** The questions about the dialogs. Only the hand of a user chooses a file whose handle Chromium gives the page. */
function DialogQuestions(): readonly IQuestion[] {
    return [
        ...["Other.pak", null].map(planned => AboutFiles(`the ordinary dialog with ${planned ?? "no choice"}`,
            async (files, { Hand: hand }) => {
                if (!await hand.Do({ Kind: "PlanDialog", File: planned })) {
                    return null;
                }

                return NameOf(await (files.ChooseUnkept?.("Archive") ?? files.Choose("Archive", false)));
            })),
        AboutFiles("the first dialog with no choice", async (files, { Hand: hand }) =>
            await hand.Do({ Kind: "PlanDialog", File: null }) ? NameOf(await files.Choose("Archive", false)) : null),
    ];
}

/** The question about the permission for a file that the page may read already, for which the browser asks nobody. */
function PermissionQuestion(): IQuestion {
    return AboutFiles("the permission to read a dropped file", async (files, { Files: source }) => {
        const file = await source.At("Other.pak");
        const given = file === null ? null : await files.AskPermission?.([file]);
        return [given === undefined, await ObstacleOf(files, file)];
    });
}

/** The questions about a drag. */
function DragQuestions(): readonly IQuestion[] {
    return [true, false].map(takesFiles => AboutFiles(
        `a drag over a place that ${takesFiles ? "takes" : "refuses"} files, and off the page`,
        async (...[, { Files: source, Hand: hand }]) => {
            const before = source.Steps.length;
            source.TakesFiles = takesFiles;
            await hand.Do({ Kind: "Drag", Files: ["Other.pak"] });
            await Until(() => source.Steps.length > before);
            await hand.Do({ Kind: "Leave" });
            await Until(() => source.Steps.at(-1)?.Kind === "Left");
            source.TakesFiles = true;
            return [...new Set(source.Steps.slice(before).map(step => step.Kind))];
        }));
}

/** The question about the files that a start finds. */
export function KeptFilesQuestion(): IQuestion {
    return AboutFiles("the files of the session before", async files => {
        const kept = await Promise.all(_names.map(name => files.ReadKept(name)));
        return Promise.all(kept.map(async file => [NameOf(file), await ObstacleOf(files, file)]));
    });
}

/** The questions about the choice of the game files. */
export function FileQuestions(): readonly IQuestion[] {
    return [
        ...CheckQuestions(),
        ...LateQuestions(),
        UnseenQuestion(),
        ...KeepQuestions(),
        ...DialogQuestions(),
        PermissionQuestion(),
        ...DragQuestions(),
        AboutFiles("a drop of a file and a folder", async (...[, { Files: source }]) =>
            (await source.Drop(["Other.pak", "Folder.pak"])).map(NameOf)),
    ];
}