import type { DotNetObstacle } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetObstacle.js";
import type { DotNetStartFailure } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetStartFailure.js";
import { ReleasedSettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Randomizer/RandomizerFiles.ts";
import { SettingsName } from "../../../../PalworldRandomizer.DomRenderer/UI/Settings/SettingsName.ts";
import { MadeUpHost } from "../../made-up-host/MadeUpHost.ts";
import type { MadeUpItem } from "../../made-up-host/MadeUpItem.ts";
import { IsDesktop, type MadeUpSystem } from "../../made-up-host/MadeUpSystem.ts";
import { CanDo, type Deed } from "../Deed.ts";
import { PointerPlace } from "../PointerPlace.ts";
import { FileNames, GameFileKinds, KeptFileNames, OtherFiles } from "../QuestionFileNames.ts";
import type { Situation } from "../Situation.ts";
import type { IHand } from "./IHand.ts";
import { KindsGame } from "./KindsGame.ts";
import { QuestionGame, QuestionIcons } from "./QuestionGame.ts";

/** The folder of the files on the made-up disk. */
const _folder = "/questions/";

/** The version of the game in the made-up archives, which GAME_VERSION in made_up_game_files.py holds too. */
const _gameVersion = "1.2.3.4";

/** What lies in the folder of the questions, as QuestionFiles.ts writes it for the real hosts. */
function QuestionDisk(system: MadeUpSystem): Readonly<Record<string, MadeUpItem>> {
    const archive: MadeUpItem = {
        Kind: "Archive", GameVersion: _gameVersion, Game: QuestionGame(system), Icons: QuestionIcons(system),
    };
    const items: Readonly<Record<keyof typeof GameFileKinds, MadeUpItem>> = {
        Archive: archive,
        Kinds: { ...archive, Game: KindsGame(system) },
        NoCages: { ...archive, Game: null },
        Mappings: { Kind: "Mappings", IsOld: false },
        OldMappings: { Kind: "Mappings", IsOld: true },
    };
    const kinds = ["Archive", "Kinds", "NoCages", "Mappings", "OldMappings"] as const;
    const files: readonly (readonly [string, MadeUpItem])[] = [
        ...kinds.flatMap(kind => GameFileKinds[kind].map(name => [name, items[kind]] as const)),
        ...OtherFiles.map(name => [name, { Kind: name === FileNames.Locked ? "Locked" : "Other" }] as const),
        [FileNames.Folder, { Kind: "Folder" }],
    ];
    return Object.fromEntries(files.map(([name, item]) => [`${_folder}${name}`, item] as const));
}

/** Why .NET cannot run in the situation. */
const _obstacles: Readonly<Partial<Record<Situation, DotNetObstacle>>> =
    { NoWorker: "WorkerFailed", UselessWorker: "NotIsolated" };

/** Why .NET does not start in the situation. */
const _failures: Readonly<Partial<Record<Situation, DotNetStartFailure>>> =
    { NoDotNet: "NotLoaded", NoMemory: "NoMemory", BrokenDotNet: "NotStarted" };

/** The made-up host as it stands before the questions, with .NET still to come where it can run. */
export function NewQuestionHost(system: MadeUpSystem, situation: Situation): MadeUpHost {
    const kept = { Archive: `${_folder}${KeptFileNames.Archive}`, Mappings: `${_folder}${KeptFileNames.Mappings}` };
    const isFirst = situation === "FirstStart";
    return new MadeUpHost({
        System: system, DotNet: _obstacles[situation] ?? "Starting", Disk: QuestionDisk(system),
        SettingsFiles: isFirst ? {} : { [SettingsName]: JSON.stringify(kept), [ReleasedSettingsName]: "{}" },
        KeptFiles: system === "Chromium" && situation === "Usual" ? kept : {},
        // The only request that needs a click comes before the first one of the page.
        IsClicked: () => false,
    });
}

/** Has .NET start as in the situation. */
export function StartDotNet(host: MadeUpHost, situation: Situation): void {
    const failure = _failures[situation];

    if (situation === "CrashingDotNet") {
        host.DotNet.End();
    } else if (failure !== undefined) {
        host.DotNet.TellStart({ Kind: "Failed", Reason: failure });
    } else if (_obstacles[situation] === undefined) {
        host.RunDotNet();
    }
}

/** Does the deeds around the made-up host. */
export class MadeUpHand implements IHand {
    /** The start of the path of each file. */
    public readonly Folder: string;

    /** Where the host pretends to run. */
    private readonly _system: MadeUpSystem;

    /** The host. */
    private readonly _host: MadeUpHost;

    /** Takes the host and where it pretends to run. */
    public constructor(system: MadeUpSystem, host: MadeUpHost) {
        this.Folder = IsDesktop(system) ? _folder : "";
        this._system = system;
        this._host = host;
    }

    /** Does the deed, if that is possible on the system. */
    public Do(deed: Deed): Promise<boolean> {
        const canDo = CanDo(this._system, deed);

        if (canDo) {
            this.DoPossible(deed);
        }

        return Promise.resolve(canDo);
    }

    /** The texts in the error log. */
    public ReadLog(): Promise<readonly string[]> {
        return Promise.resolve([...this._host.Errors]);
    }

    /** Does the deed. */
    private DoPossible(deed: Deed): void {
        const {
            DotNet: dotNet, Dialogs: dialogs, Disk: disk, Drags: drags, Icons: icons, Storage: storage,
        } = this._host;

        switch (deed.Kind) {
            case "SetAccess":
                storage.SetAccess(deed.File, deed.Access);
                break;
            case "Replace":
                disk.Put(`${_folder}${deed.File}`, { Kind: "Other" });
                break;
            case "Remove":
                disk.Remove(`${_folder}${deed.File}`);
                break;
            case "Drag":
                drags.Move(PointerPlace);
                break;
            case "Drop":
                drags.Move(PointerPlace);
                drags.Drop(PointerPlace, deed.Files.map(name => `${_folder}${name}`));
                break;
            case "Leave":
                drags.Leave();
                break;
            case "PickDropped":
            case "PlanDialog":
                dialogs.Plan(deed.File === null ? null : `${_folder}${deed.File}`);
                break;
            case "LockIcon":
                icons.Lock("PalIcon/T_MadeUpPal.png");
                icons.Lock("PalIcon\\T_MadeUpPal.png");
                break;
            case "EndDotNet":
                dotNet.End();
                break;
        }
    }
}