import type { ISettingsStorage } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/ISettingsStorage.js";
import type { IUIHost } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import { RandomizerSettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Randomizer/RandomizerFiles.ts";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import type { FileAccess } from "../../made-up-host/FileAccess.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { AnswerOf } from "./Waiting.ts";

/** The milliseconds after which an answer about a settings file is late. */
const _limit = 2000;

/** Letters that a wrong encoding or a changed end of a line damages. */
const _letters = "\u017B\u0131\u0307 \uAC70\uB300\uD55C \u{1F600}\r\n\u2028\"";

/** The parts of the host that keep settings and save them. */
const _parts = ["Settings", "RandomizerSettings"] as const;

/** The name of one of these parts. */
type StorageName = (typeof _parts)[number];

/** The name of the file in which the desktop app keeps the settings. */
const _files: Readonly<Record<StorageName, string>> =
    { Settings: SettingsName, RandomizerSettings: RandomizerSettingsName };

/** What the system can refuse, with what a question calls it. */
const _refusals: readonly (readonly [FileAccess, string])[] = [
    ["ReadOnly", "a folder in which the system lets the app save nothing"],
    ["FullDisk", "a full disk"],
    ["Locked", "a file that the system does not let the app read"],
];

/** Asks for something of the settings, or answers null where the host has none. */
function AboutStorage(part: StorageName, name: string,
    ask: (storage: ISettingsStorage, asked: IAsked) => Promise<unknown>): IQuestion {
    return {
        Name: `${part}: ${name}`,
        Limit: _limit,

        /** Asks. */
        async Ask(asked) {
            const storage: IUIHost[StorageName] = asked.Host[part];
            return storage === null ? null : ask(storage, asked);
        },
    };
}

/** Asks for something that changes the settings, which then get the text that they had before. */
function AboutChange(part: StorageName, name: string,
    ask: (storage: ISettingsStorage, before: string | null, asked: IAsked) => Promise<unknown>): IQuestion {
    return AboutStorage(part, name, async (storage, asked) => {
        const before = await storage.Read();

        try {
            return await ask(storage, before, asked);
        } finally {
            await storage.Change(() => before ?? "{}");
        }
    });
}

/** Saves the text one. Gives what the save handed its function, once for each call of it. */
async function HandedBySave(storage: ISettingsStorage): Promise<readonly (string | null)[]> {
    const handed: (string | null)[] = [];
    await storage.Change(text => {
        handed.push(text);
        return "one";
    });
    return handed;
}

/** What the settings do for the UI. */
function KeptTextQuestions(part: StorageName): readonly IQuestion[] {
    return [
        AboutChange(part, "what a save hands its function and what it leaves", async (storage, before) => {
            const handed = await HandedBySave(storage);
            return [handed.length, handed[0] === before, await storage.Read()];
        }),
        AboutChange(part, "two saves at the same time", async storage => {
            await storage.Change(() => "");
            await Promise.all(["a", "b"].map(letter => storage.Change(text => `${text ?? ""}${letter}`)));
            const both = await storage.Read();
            return both?.length === 2 && both.includes("a") && both.includes("b");
        }),
        AboutChange(part, "a save whose function throws", async (storage, before) => {
            const answer = await AnswerOf(() => storage.Change(() => {
                throw new Error("The function of the question throws.");
            }));
            return [answer, await storage.Read() === before];
        }),
        AboutChange(part, "letters, ends of lines and an empty text", async storage => {
            await storage.Change(() => _letters);
            const letters = await storage.Read();
            await storage.Change(() => "");
            return [letters === _letters, await storage.Read()];
        }),
    ];
}

/** What the host does with the kept game files, which it has among the settings of the app: whether each call fails. */
async function KeptFileAnswers({ GameFiles: files }: IUIHost): Promise<readonly unknown[]> {
    const read = await AnswerOf(() => files?.ReadKept("Archive"));
    return [read === "fails", await AnswerOf(() => files?.Keep("Archive", null))];
}

/** What the host answers while the system refuses to save the settings, or also to read them. */
function RefusalQuestion(part: StorageName, access: FileAccess, name: string): IQuestion {
    return AboutChange(part, name, async (storage, ...[, { Hand: hand, Host: host }]) => {
        const file = _files[part];
        await storage.Change(() => "kept");

        if (!await hand.Do({ Kind: "SetAccess", File: file, Access: access })) {
            return null;
        }

        const read = await AnswerOf(() => storage.Read());
        const change = await AnswerOf(() => storage.Change(() => "x".repeat(100)));
        const kept = part === "Settings" ? await KeptFileAnswers(host) : null;
        await hand.Do({ Kind: "SetAccess", File: file, Access: "Free" });
        const after = await AnswerOf(() => storage.Read());
        const again = await AnswerOf(() => storage.Change(() => "saved again"));
        return [read, change, kept, after, again === undefined, await storage.Read()];
    });
}

/** The question about the first save of all, for which no file is there. */
export function FirstSaveQuestion(): IQuestion {
    return AboutChange("Settings", "what the first save of all hands its function", HandedBySave);
}

/** The questions about the settings files that a start finds, or does not find. */
export function FoundTextQuestions(): readonly IQuestion[] {
    return [
        AboutStorage("Settings", "whether an earlier session saved a text", async storage =>
            await storage.Read() !== null),
        AboutStorage("RandomizerSettings", "the text before the first save", storage => storage.Read()),
        {
            Name: "ReleasedSettings: the text of version 2.x",
            Limit: _limit,
            Ask: async ({ Host: host }) => host.ReleasedSettings === null ? null : host.ReleasedSettings.Read(),
        },
    ];
}

/** The questions about the settings files of the host. */
export function StorageQuestions(): readonly IQuestion[] {
    return _parts.flatMap(part => [...KeptTextQuestions(part),
        ..._refusals.map(([access, name]) => RefusalQuestion(part, access, name))]);
}