import { IsText } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MessageFields.ts";
import type { IQuestion } from "./IQuestion.ts";
import { DotNetStartLimit, IconNamesLeft } from "./GameDataQuestions.ts";
import { AnswerOf, Until } from "./Waiting.ts";

/** The milliseconds after which one of these answers is late. */
const _limit = 2000;

/** The name under which the first question leaves the states of the start of .NET. */
const _dotNetStart = "start of .NET";

/** The names of the icons that an earlier question left, or none when it left none. */
function LeftIconNames(left: ReadonlyMap<string, unknown>): readonly string[] {
    const names = left.get(IconNamesLeft);
    return Array.isArray(names) ? names.filter(IsText) : [];
}

/** The first question, which the host gets before its call of the UI ends. */
export function PartsQuestion(): IQuestion {
    return {
        Name: "The parts of the host",
        Limit: _limit,
        Ask: ({ Host: host }) => Promise.resolve([
            host.Window, host.DotNet, host.DotNetStart, host.Settings, host.RandomizerSettings, host.ReleasedSettings,
            host.GameFiles, host.FileDrags, host.GameData, host.Icons,
        ].map(part => typeof part === "string" ? part : part !== null)),
    };
}

/** The question about the start of .NET in the page, before it runs. */
export function EarlyStartQuestion(): IQuestion {
    return {
        Name: "DotNetStart: the state that a watch tells during the call",
        Limit: _limit,

        /** Watches the start. */
        Ask({ Host: host, Left: left }) {
            const kinds: string[] = [];
            host.DotNetStart?.Watch(state => {
                kinds.push(state.Kind === "Failed" ? `${state.Kind} ${state.Reason}` : state.Kind);
            });
            left.set(_dotNetStart, kinds);
            return Promise.resolve([...kinds]);
        },
    };
}

/** The questions about the installation and the start of .NET once it runs. */
export function DotNetQuestions(): readonly IQuestion[] {
    return [
        {
            Name: "DotNetStart: the states until .NET runs or fails",
            Limit: DotNetStartLimit,

            /** Waits for the start. */
            async Ask({ Host: host, Left: left }) {
                const kinds: unknown = left.get(_dotNetStart);

                if (host.DotNetStart === null || !Array.isArray(kinds)) {
                    return null;
                }

                await Until("another state than Starting", () => kinds.at(-1) !== "Starting", DotNetStartLimit);
                return kinds.filter(IsText);
            },
        },
        {
            Name: "DotNet: the installation where the app found .NET",
            Limit: _limit,

            /** Watches the installation, which never began. */
            Ask({ Host: { DotNet: setup } }) {
                if (setup === null || typeof setup === "string") {
                    return Promise.resolve(setup);
                }

                const kinds: string[] = [];
                const end = setup.Watch(state => {
                    kinds.push(state.Kind);
                });
                setup.Retry();
                end();
                return Promise.resolve([setup.DownloadPage, kinds]);
            },
        },
    ];
}

/** The questions about the icons that a loading saved. */
export function IconQuestions(): readonly IQuestion[] {
    return [{
        Name: "Icons: each icon that the lists tell, and a name without an icon",
        Limit: _limit,

        /** Reads the icons. */
        async Ask({ Host: { Icons: icons }, Left: left }) {
            const names = [...LeftIconNames(left), "PalIcon/T_none.png"];
            const pictures = await Promise.all(names.map(name => icons.Read(name)));
            return pictures.map(picture => picture && [picture.type, picture.size > 0]);
        },
    }];
}

/** The question about an icon that the system refuses, after which the host reads none of its name any more. */
export function LockedIconQuestion(): IQuestion {
    return {
        Name: "Icons: an icon that the system does not let the app read",
        Limit: _limit,

        /** Reads the icon of the Pal. */
        async Ask({ Host: { Icons: icons }, Hand: hand, Left: left }) {
            const [name] = LeftIconNames(left);
            return name !== undefined && await hand.Do({ Kind: "LockIcon" }) ? AnswerOf(() => icons.Read(name)) : null;
        },
    };
}