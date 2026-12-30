import type { ISettingsStorage } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/ISettingsStorage.js";
import type { IUIHost } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import type { FileAccess } from "../../made-up-host/FileAccess.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { AnswerOf } from "./Waiting.ts";

/** The milliseconds after which an answer about a settings file is late. */
const _limit = 2000;

/** Letters that a wrong encoding or a changed end of a line damages. */
const _letters = "\u017B\u0131\u0307 \uAC70\uB300\uD55C \u{1F600}\r\n\u2028\"";

/** The parts of the host that keep settings and save them. */
type StorageName = "Settings" | "RandomizerSettings";

/** The name of the file in which the desktop app keeps the settings. */
const _files: Readonly<Record<StorageName, string>> =
    { Settings: "Setup.json", RandomizerSettings: "RandomizerSettings.json" };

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

/** What the settings do for the UI. The questions leave them as they were. */
function KeptTextQuestions(part: StorageName): readonly IQuestion[] {
    return [
        AboutStorage(part, "what a save hands its function and what it leaves", async storage => {
            const before = await storage.Read();
            const handed: (string | null)[] = [];
            await storage.Change(text => {
                handed.push(text);
                return "one";
            });
            const after = await storage.Read();
            await storage.Change(() => before ?? "{}");
            return [handed.length, handed[0] === before, after];
        }),
        AboutStorage(part, "two saves at the same time", async storage => {
            const before = await storage.Read();
            await storage.Change(() => "");
            await Promise.all(["a", "b"].map(letter => storage.Change(text => `${text ?? ""}${letter}`)));
            const both = await storage.Read();
            await storage.Change(() => before ?? "{}");
            return both?.length === 2 && both.includes("a") && both.includes("b");
        }),
        AboutStorage(part, "a save whose function throws", async storage => {
            const before = await storage.Read();
            const answer = await AnswerOf(() => storage.Change(() => {
                throw new Error("The function of the question throws.");
            }));
            return [answer, await storage.Read() === before];
        }),
        AboutStorage(part, "letters, ends of lines and an empty text", async storage => {
            const before = await storage.Read();
            await storage.Change(() => _letters);
            const letters = await storage.Read();
            await storage.Change(() => "");
            const nothing = await storage.Read();
            await storage.Change(() => before ?? "{}");
            return [letters === _letters, nothing];
        }),
    ];
}

/** What the host answers while the system refuses to save the settings, or also to read them. */
function RefusalQuestion(part: StorageName, access: FileAccess, name: string): IQuestion {
    return AboutStorage(part, name, async (storage, { Hand: hand }) => {
        const file = _files[part];
        const before = await storage.Read();
        await storage.Change(() => "kept");

        if (!await hand.Do({ Kind: "SetAccess", File: file, Access: access })) {
            await storage.Change(() => before ?? "{}");
            return null;
        }

        const read = await AnswerOf(() => storage.Read());
        const change = await AnswerOf(() => storage.Change(() => "x".repeat(100)));
        await hand.Do({ Kind: "SetAccess", File: file, Access: "Free" });
        const after = await AnswerOf(() => storage.Read());
        const again = await AnswerOf(() => storage.Change(() => "saved again"));
        const saved = await AnswerOf(() => storage.Read());
        await storage.Change(() => before ?? "{}");
        return [read, change, after, again === undefined, saved];
    });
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
    const parts = ["Settings", "RandomizerSettings"] as const;
    return parts.flatMap(part => [...KeptTextQuestions(part),
        ..._refusals.map(([access, name]) => RefusalQuestion(part, access, name))]);
}