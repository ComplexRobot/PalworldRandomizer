import type { GameDataState } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameDataState.js";
import type { IGameCharacter } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";
import type { IGameFile } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameLists } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { Until } from "./Waiting.ts";

/** The milliseconds after which the last state of a request is late. */
const _limit = 10_000;

/** The kinds of states after which .NET tells nothing more. */
const _lastKinds: readonly string[] = ["Refused", "Ready", "LoadingFailed", "Stopped"];

/** The languages whose names and words the answers hold. The second one lacks some, and the third one all. */
const _languages: readonly string[] = ["en", "de", "nl", "ja"];

/** The archives of the pairs that .NET does not load: a good one, a file that is none, and one that it may not read. */
const _archives: readonly string[] = ["Archive.pak", "Other.pak", "Locked.pak"];

/** The mapping files of these pairs, among them one from before an update of the game. */
const _mappings: readonly string[] = ["Mappings.usmap", "Old.usmap", "Other.pak", "Locked.pak"];

/** The pairs of files that .NET refuses or cannot load. */
const _pairs: readonly (readonly [string, string])[] = [
    ..._archives.flatMap(archive => _mappings.map(mappings => [archive, mappings] as const))
        .filter(([archive, mappings]) => archive !== "Archive.pak" || mappings !== "Mappings.usmap"),
    ["NoCages.pak", "Mappings.usmap"],
];

/** The state as JSON can hold it, without the text of an error, which differs between the hosts. */
function Plain(state: GameDataState): Readonly<Record<string, unknown>> {
    return Object.fromEntries(Object.entries(state).filter(([field]) => field !== "Lists")
        .map(([field, value]: [string, unknown]) => [field, field === "Error" ? value !== null : value] as const));
}

/** Collects the states of a request until the last one. */
class Request {
    /** The states. */
    public readonly States: GameDataState[] = [];

    /** Ends the request. */
    public readonly End: () => void;

    /** Whether the host told a state during the call. */
    public readonly IsToldDuringCall: boolean;

    /** Asks the host to test and load the files. */
    public constructor({ Host: host }: IAsked, archive: IGameFile, mappings: IGameFile) {
        this.End = host.GameData?.Load({ Archive: archive, Mappings: mappings }, "", state => {
            this.States.push(state);
        }) ?? (() => undefined);
        this.IsToldDuringCall = this.States.length > 0;
    }

    /** The states up to the last one. */
    public async Finished(): Promise<readonly unknown[]> {
        await Until(() => _lastKinds.includes(this.States.at(-1)?.Kind ?? ""));
        return this.States.map(Plain);
    }
}

/** The file of the name, which every system can give. */
async function FileAt({ Files: files }: IAsked, name: string): Promise<IGameFile> {
    const file = await files.At(name);

    if (file === null) {
        throw new Error(`The host gave no file for ${name}.`);
    }

    return file;
}

/** Makes a request for the files of the names. */
async function RequestFor(asked: IAsked, archive: string, mappings: string): Promise<Request> {
    return new Request(asked, await FileAt(asked, archive), await FileAt(asked, mappings));
}

/** The name of an icon with the separator that every system but Windows has. */
function IconName(name: string | null): string | null {
    return name?.replaceAll("\\", "/") ?? null;
}

/** The name of each icon that the lists tell, that of the first character first. */
function IconNames(lists: IGameLists): readonly string[] {
    const pictured = [...lists.Characters, ...lists.ElementTypes, ...lists.WorkKinds].map(value => value.Icon);
    return [...new Set([...pictured, lists.AlphaIcon, lists.NightIcon])].filter(name => name !== null);
}

/** What the lists tell about the character. */
function CharacterFacts(character: IGameCharacter): Readonly<Record<string, unknown>> {
    const { Names: names, Icon: icon, ...facts } = character;
    return { ...facts, Icon: IconName(icon), Names: _languages.map(language => names.get(language)) };
}

/** What the lists tell, in a form that JSON can hold. */
function ListFacts(lists: IGameLists): Readonly<Record<string, unknown>> {
    return {
        Characters: lists.Characters.map(CharacterFacts),
        Areas: lists.Areas.map(area => ({ ...area, Characters: area.Characters.map(character => character.Symbol) })),
        Values: [...lists.ElementTypes, ...lists.WorkKinds].map(value => [value.Name, IconName(value.Icon)]),
        Icons: [lists.AlphaIcon, lists.NightIcon].map(IconName),
        Words: _languages.map(language => {
            const { Elements: elements, WorkKinds: kinds, ...words } = lists.Words.get(language) ?? {};
            return { ...words, Elements: [...elements ?? []], WorkKinds: [...kinds ?? []] };
        }),
    };
}

/** The name under which the first question leaves its request, which waits for .NET. */
const _waiting = "waiting request";

/** The name under which a question leaves the names of the icons. */
export const IconNamesLeft = "icon names";

/** The question that the host gets before .NET runs. */
export function EarlyDataQuestion(): IQuestion {
    return {
        Name: "GameData: a request before .NET runs",
        Limit: _limit,

        /** Asks for two good files. */
        async Ask(asked) {
            const request = await RequestFor(asked, "Archive.pak", "Mappings.usmap");
            asked.Left.set(_waiting, request);
            return [request.IsToldDuringCall, request.States.map(Plain)];
        },
    };
}

/** The question about the request that waited for .NET. */
export function WaitingRequestQuestion(): IQuestion {
    return {
        Name: "GameData: that request once .NET runs or fails, and the lists of the game",
        Limit: 30_000,

        /** Waits for the request of the first question. */
        async Ask({ Left: left }) {
            const request = left.get(_waiting);

            if (!(request instanceof Request)) {
                return "no request";
            }

            const states = await request.Finished();
            const ready = request.States.find(state => state.Kind === "Ready");
            const lists = ready?.Lists ?? null;
            left.set(IconNamesLeft, lists && IconNames(lists));
            return [states, lists && ListFacts(lists)];
        },
    };
}

/** The question about files that the host kept, for which a browser first needs the permission of the user. */
export function KeptRequestQuestion(): IQuestion {
    return {
        Name: "GameData: the files of the session before",
        Limit: _limit,

        /** Asks for both files as they are. */
        async Ask(asked) {
            const files = asked.Host.GameFiles;
            const archive = await files?.ReadKept("Archive") ?? null;
            const mappings = await files?.ReadKept("Mappings") ?? null;
            return archive && mappings && new Request(asked, archive, mappings).Finished();
        },
    };
}

/** The questions about the test and the loading of the game files. */
export function GameDataQuestions(): readonly IQuestion[] {
    return [
        ..._pairs.map(([archive, mappings]) => ({
            Name: `GameData: ${archive} with ${mappings}`,
            Limit: _limit,

            /** Asks for the files. */
            async Ask(asked: IAsked) {
                const request = await RequestFor(asked, archive, mappings);
                return [request.IsToldDuringCall, await request.Finished()];
            },
        })),
        {
            Name: "GameData: a removed archive",
            Limit: _limit,

            /** Asks for an archive that another program removes after the choice. */
            async Ask(asked) {
                const archive = await FileAt(asked, "Gone.pak");
                const mappings = await FileAt(asked, "Mappings.usmap");
                await asked.Hand.Do({ Kind: "Remove", File: "Gone.pak" });
                return new Request(asked, archive, mappings).Finished();
            },
        },
        {
            Name: "GameData: a second request ends the first, and an ended one hears nothing",
            Limit: _limit,

            /** Makes three requests in one turn of the page, and ends the second one. */
            async Ask(asked) {
                const archive = await FileAt(asked, "Archive.pak");
                const mappings = await FileAt(asked, "Mappings.usmap");
                const first = new Request(asked, archive, mappings);
                const second = new Request(asked, archive, mappings);
                second.End();
                const states = await new Request(asked, archive, mappings).Finished();
                return [first.States.length, second.States.length, states];
            },
        },
    ];
}

/** The question about the end of .NET, after which it takes no request any more. */
export function DotNetEndQuestion(): IQuestion {
    return {
        Name: "GameData: the end of .NET, and a request after it",
        Limit: _limit,

        /** Has .NET end while the UI follows a request. */
        async Ask(asked) {
            const request = await RequestFor(asked, "Archive.pak", "Mappings.usmap");
            await request.Finished();

            if (!await asked.Hand.Do({ Kind: "EndDotNet" })) {
                return null;
            }

            await Until(() => request.States.at(-1)?.Kind === "Stopped");
            const later = await RequestFor(asked, "Archive.pak", "Mappings.usmap");
            return [request.States.map(Plain).slice(-1), later.IsToldDuringCall, later.States.map(Plain)];
        },
    };
}