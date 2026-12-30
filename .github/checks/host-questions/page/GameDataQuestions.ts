import type { GameDataState } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/GameDataState.js";
import type { IGameCharacter } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameCharacter.js";
import type { IGameFile } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IGameLists } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameLists.js";
import { FileNames } from "../QuestionFileNames.ts";
import type { IAsked } from "./IAsked.ts";
import type { IQuestion } from "./IQuestion.ts";
import { Until } from "./Waiting.ts";

/** The milliseconds after which the last state of a request is late. */
const _limit = 10_000;

/** The milliseconds after which that state is late for a request that also waits for the start of .NET. */
const _startLimit = 30_000;

/** The kinds of states after which .NET tells nothing more. */
const _lastKinds: readonly string[] = ["Refused", "Ready", "LoadingFailed", "Stopped"];

/** The languages whose names and words the answers hold. The second one lacks some, and the third one all. */
const _languages: readonly string[] = ["en", "de", "nl", "ja"];

/** The archives of the pairs that .NET does not load: a good one, a file that is none, and one that it may not read. */
const _archives: readonly string[] = [FileNames.Archive, FileNames.Other, FileNames.Locked];

/** The mapping files of these pairs, among them one from before an update of the game. */
const _mappings: readonly string[] = [FileNames.Mappings, FileNames.OldMappings, FileNames.Other, FileNames.Locked];

/** The pairs of files that .NET refuses or cannot load. */
const _pairs: readonly (readonly [string, string])[] = [
    ..._archives.flatMap(archive => _mappings.map(mappings => [archive, mappings] as const))
        .filter(([archive, mappings]) => archive !== FileNames.Archive || mappings !== FileNames.Mappings),
    [FileNames.NoCages, FileNames.Mappings],
];

/** The number of settled promises after which another state in the same turn would long have come. */
const _turnSteps = 100;

/** The state as JSON can hold it, without the text of an error, which differs between the hosts. */
function Plain(state: GameDataState): Readonly<Record<string, unknown>> {
    return Object.fromEntries(Object.entries(state).filter(([field]) => field !== "Lists")
        .map(([field, value]: [string, unknown]) => [field, field === "Error" ? value !== null : value] as const));
}

/** Collects the states of a request until the last one. */
class Request {
    /** Ends the request. */
    public readonly End: () => void;

    /** Whether the host told a state during the call. */
    public readonly IsToldDuringCall: boolean;

    /** The states so far. */
    private readonly _states: GameDataState[] = [];

    /** Whether each state after the call so far came in a turn of the page of its own. */
    private _hasOwnTurns = true;

    /** The number of the states whose turn goes on. */
    private _open = 0;

    /** Asks the host to test and load the files. */
    public constructor({ Host: host }: IAsked, archive: IGameFile, mappings: IGameFile) {
        let isCalled = false;
        this.End = host.GameData?.Load({ Archive: archive, Mappings: mappings }, "", state => {
            this._states.push(state);

            if (isCalled) {
                this.WatchTurn().catch(reportError);
            }
        }) ?? (() => undefined);
        isCalled = true;
        this.IsToldDuringCall = this._states.length > 0;
    }

    /** The states so far. */
    public get States(): readonly GameDataState[] {
        return this._states;
    }

    /** Whether each state after the call so far came in a turn of the page of its own. */
    public get HasOwnTurns(): boolean {
        return this._hasOwnTurns;
    }

    /** The states up to the last one. */
    public async Finished(wait = _limit): Promise<readonly unknown[]> {
        await Until("the last state of the request", () => _lastKinds.includes(this._states.at(-1)?.Kind ?? ""), wait);
        return this._states.map(Plain);
    }

    /** Notes whether another state comes in this turn, which ends only after each promise that settles in it. */
    private async WatchTurn(): Promise<void> {
        this._hasOwnTurns &&= this._open === 0;
        this._open++;

        for (let steps = 0; steps < _turnSteps; steps++) {
            await Promise.resolve();
        }

        this._open--;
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
            const request = await RequestFor(asked, FileNames.Archive, FileNames.Mappings);
            asked.Left.set(_waiting, request);
            return [request.IsToldDuringCall, request.States.map(Plain)];
        },
    };
}

/** The question about the request that waited for .NET. */
export function WaitingRequestQuestion(): IQuestion {
    return {
        Name: "GameData: that request once .NET runs or fails, and the lists of the game",
        Limit: _startLimit,

        /** Waits for the request of the first question. */
        async Ask({ Left: left }) {
            const request = left.get(_waiting);

            if (!(request instanceof Request)) {
                throw new Error("The first question left no request.");
            }

            const states = await request.Finished(_startLimit);
            const ready = request.States.find(state => state.Kind === "Ready");
            const lists = ready?.Lists ?? null;
            left.set(IconNamesLeft, lists && IconNames(lists));
            return [states, request.HasOwnTurns, lists && ListFacts(lists)];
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
            Name: "GameData: the lists of a game with every kind of character",
            Limit: _limit,

            /** Loads the game. */
            async Ask(asked) {
                const request = await RequestFor(asked, FileNames.Kinds, FileNames.Mappings);
                const states = await request.Finished();
                const lists = request.States.find(state => state.Kind === "Ready")?.Lists;
                return [states, lists && ListFacts(lists)];
            },
        },
        {
            Name: "GameData: a removed archive",
            Limit: _limit,

            /** Asks for an archive that another program removes after the choice. */
            async Ask(asked) {
                const archive = await FileAt(asked, FileNames.Gone);
                const mappings = await FileAt(asked, FileNames.Mappings);
                await asked.Hand.Do({ Kind: "Remove", File: FileNames.Gone });
                return new Request(asked, archive, mappings).Finished();
            },
        },
        {
            Name: "GameData: a second request ends the first, and an ended one hears nothing",
            Limit: _limit,

            /** Makes three requests in one turn of the page, and ends the second one. */
            async Ask(asked) {
                const archive = await FileAt(asked, FileNames.Archive);
                const mappings = await FileAt(asked, FileNames.Mappings);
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
            const request = await RequestFor(asked, FileNames.Archive, FileNames.Mappings);
            await request.Finished();

            if (!await asked.Hand.Do({ Kind: "EndDotNet" })) {
                return null;
            }

            await Until("the end of .NET", () => request.States.at(-1)?.Kind === "Stopped");
            const later = await RequestFor(asked, FileNames.Archive, FileNames.Mappings);
            return [request.States.map(Plain).slice(-1), later.IsToldDuringCall, later.States.map(Plain)];
        },
    };
}