import { Watchers } from "../../../PalworldRandomizer.DomRenderer/Renderer/Watchers.ts";
import { DotNetVersion } from "../../../PalworldRandomizer.DomRenderer/Tauri/DotNetVersion.ts";
import type { DotNetStartState } from "../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetStartState.js";
import type { IDotNetSetup } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IDotNetSetup.js";
import type { IDotNetStart } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IDotNetStart.js";
import type { MadeUpGameData } from "./MadeUpGameData.ts";

/** The .NET of the made-up host. The desktop app finds it installed, and a test brings about its start in a browser. */
export class MadeUpDotNet {
    /** The test and the loading of the game files, which need .NET. */
    private readonly _gameData: Pick<MadeUpGameData, "NoteDotNet">;

    /** Take each state of the start. */
    private readonly _startWatchers = new Watchers<DotNetStartState>();

    /** The present state of the start. */
    private _start: DotNetStartState = { Kind: "Starting" };

    /** Takes what needs .NET. */
    public constructor(gameData: Pick<MadeUpGameData, "NoteDotNet">) {
        this._gameData = gameData;
    }

    /** The installation, as the UI of the desktop app gets it. It tells no state, because the app found .NET. */
    public Setup(): IDotNetSetup {
        return {
            DownloadPage: `https://dotnet.microsoft.com/download/dotnet/${DotNetVersion}`,
            Watch: () => () => undefined,
            Retry: () => undefined,
            OpenDownloadPage: () => undefined,
        };
    }

    /** The start, as the UI of the browser version gets it. */
    public Start(): IDotNetStart {
        return {
            /** Hands the callback the present state now, and each later one. */
            Watch: changed => {
                this._startWatchers.Add(changed);
                changed(this._start);
            },
        };
    }

    /** Brings the start in the browser version to the state. */
    public TellStart(state: DotNetStartState): void {
        this._start = state;
        this._startWatchers.Tell(state);

        if (state.Kind === "Starting") {
            this._gameData.NoteDotNet("Waiting");
        } else {
            this._gameData.NoteDotNet(state.Kind === "Running" ? "Running" : "Stopped");
        }
    }

    /** Notes that no .NET runs from now on, whether one ran before or none can. Its start keeps its last state. */
    public End(): void {
        this._gameData.NoteDotNet("Stopped");
    }
}