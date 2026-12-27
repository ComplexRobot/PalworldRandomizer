import type { GameDataState } from "../Host/GameDataState.js";
import type { GameFilePair } from "../Host/GameFilePair.js";
import type { IGameData } from "../Host/IGameData.js";

/** The requests for a test of the game files, of which only the newest one counts. */
export class NewestRequest {
    /** Tests the files. */
    private readonly _data: IGameData;

    /** The number of requests that began or ended so far. */
    private _count = 0;

    /** Ends the present request, or null without one. */
    private _end: (() => void) | null = null;

    /** Keeps what tests the files. */
    public constructor(data: IGameData) {
        this._data = data;
    }

    /** Ends the request before and hands each state of the new one to take, until the next start or end. */
    public Start(files: GameFilePair, gameVersion: string, take: (state: GameDataState) => void): void {
        this.End();
        const count = this._count;
        this._end = this._data.Load(files, gameVersion, state => {
            if (count === this._count) {
                take(state);
            }
        });
    }

    /** Ends the present request, if any. */
    public End(): void {
        this._count++;
        this._end?.();
        this._end = null;
    }
}