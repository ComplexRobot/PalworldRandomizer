import type { FileDrag } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/FileDrag.js";
import type { IGameFile } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";
import type { IUIHost } from "../../../../PalworldRandomizer.DomRenderer/UI/Host/IUIHost.js";
import type { IHand } from "./IHand.ts";
import { Until } from "./Waiting.ts";

/** The files of the questions, as the host hands them to the UI: by their paths, or else by a drop of the user. */
export class FileSource {
    /** The host. */
    private readonly _host: IUIHost;

    /** Drops the files. */
    private readonly _hand: IHand;

    /** Each step of a drag that the host told. */
    private readonly _steps: FileDrag[] = [];

    /** Whether the page takes files at the place of the pointer. */
    private _takesFiles = true;

    /** Watches the drags of the host. */
    public constructor(host: IUIHost, hand: IHand) {
        this._host = host;
        this._hand = hand;
        host.FileDrags?.Watch(step => {
            this._steps.push(step);
            return this._takesFiles;
        });
    }

    /** Each step of a drag that the host told, in their order. */
    public get Steps(): readonly FileDrag[] {
        return this._steps;
    }

    /** Has the page take files at the place of the pointer from now on, or refuse them. */
    public SetTakes(takesFiles: boolean): void {
        this._takesFiles = takesFiles;
    }

    /** Drops the files and gives them once the host has told the drop, or gives none where no drop can come. */
    public async Drop(names: readonly string[]): Promise<readonly IGameFile[]> {
        const before = this._steps.length;

        if (!await this._hand.Do({ Kind: "Drop", Files: names })) {
            return [];
        }

        await Until("the drop", () => this._steps.slice(before).some(step => step.Kind === "Dropped"));
        const dropped = this._steps.findLast(step => step.Kind === "Dropped");
        return dropped?.Files ?? [];
    }

    /** The file of the name in the folder of the questions, or null where only the hand of a user could choose it. */
    public async At(name: string): Promise<IGameFile | null> {
        const typed = this._host.GameFiles?.FileAt?.(`${this._hand.Folder}${name}`) ?? null;
        return typed ?? (await this.Drop([name]))[0] ?? null;
    }
}