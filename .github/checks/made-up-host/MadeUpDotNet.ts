import { Watchers } from "../../../PalworldRandomizer.DomRenderer/Renderer/Watchers.ts";
import type { DotNetStartState } from "../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetStartState.js";
import type { DotNetState } from "../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetState.js";
import type { IDotNetSetup } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IDotNetSetup.js";
import type { IDotNetStart } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IDotNetStart.js";
import type { MadeUpGameData } from "./MadeUpGameData.ts";

/** The .NET of the made-up host, whose installation or start a test brings about. */
export class MadeUpDotNet {
    /** The test and the loading of the game files, which need .NET. */
    private readonly _gameData: Pick<MadeUpGameData, "NoteDotNet">;

    /** Take each state of the installation. */
    private readonly _setupWatchers = new Watchers<DotNetState>();

    /** Take each state of the start. */
    private readonly _startWatchers = new Watchers<DotNetStartState>();

    /** The present state of the installation, or null while the app has installed nothing. */
    private _setup: DotNetState | null = null;

    /** The present state of the start. */
    private _start: DotNetStartState = { Kind: "Starting" };

    /** Whether the UI asked for Microsoft's page. */
    private _hasOpenedPage = false;

    /** Takes what needs .NET. */
    public constructor(gameData: Pick<MadeUpGameData, "NoteDotNet">) {
        this._gameData = gameData;
    }

    /** Whether the UI opened the page for downloading .NET. */
    public get HasOpenedPage(): boolean {
        return this._hasOpenedPage;
    }

    /** The installation, as the UI of the desktop app gets it. */
    public Setup(): IDotNetSetup {
        return {
            DownloadPage: "https://dotnet.microsoft.com/download/dotnet/11.0",

            /** Hands the callback the present state now, unless the app has installed nothing, and each later one. */
            Watch: changed => {
                const endWatch = this._setupWatchers.Add(changed);

                if (this._setup !== null) {
                    changed(this._setup);
                }

                return endWatch;
            },

            /** Begins the installation again after a failed one. */
            Retry: () => {
                if (this._setup?.Kind === "Failed") {
                    this.TellSetup({ Kind: "Installing", Percent: null });
                }
            },

            /** Notes the wish. */
            OpenDownloadPage: () => {
                this._hasOpenedPage = true;
            },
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

    /** Brings the installation of the desktop app to the state. */
    public TellSetup(state: DotNetState): void {
        this._setup = state;
        this._setupWatchers.Tell(state);

        if (state.Kind === "Installed") {
            this._gameData.NoteDotNet("Running");
        } else {
            this._gameData.NoteDotNet(state.Kind === "ProgramFailed" ? "Stopped" : "Waiting");
        }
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

    /** Ends .NET, which had run. Its start and its installation keep their last state. */
    public End(): void {
        this._gameData.NoteDotNet("Stopped");
    }
}