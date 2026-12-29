import type { IIconFiles } from "../Host/IIconFiles.js";
import type { IconState } from "./IconState.ts";
import type { IIconPictures } from "./IIconPictures.ts";

/**
 * The most icons in memory that nothing shows, so that a list which scrolls back reads none of them again. This holds
 * those of all characters of the game. An icon has about 19 KB, so they take about 23 MB.
 */
export const MostUnused = 1200;

/** The state of an icon that the app has not read yet. */
const _reading: IconState = { Kind: "Reading" };

/** The state of an icon without a picture. */
const _missing: IconState = { Kind: "Missing" };

/** An icon in memory. */
interface IHeldIcon {
    /** What the app knows of it. */
    State: IconState;

    /** How often the app began to read it. Only the answer to the last read counts. */
    Reads: number;

    /** The functions that follow its state. */
    readonly Watchers: Set<() => void>;
}

/** Ends the address of the picture in the state, if any, so that the browser gives back its memory. */
function EndPicture(state: IconState): void {
    if (state.Kind === "Read") {
        URL.revokeObjectURL(state.Address);
    }
}

/**
 * The pictures of the icons that the host saved. This reads an icon once for everything that shows it, and keeps it in
 * memory while something shows it. Of the others, it keeps those that showed last.
 */
export class IconPictures implements IIconPictures {
    /** Reads the icons. */
    private readonly _files: IIconFiles;

    /** Logs an error. */
    private readonly _log: (error: unknown) => void;

    /** The icons in memory by their names. Those that nothing shows stand in the order in which they last showed. */
    private readonly _icons = new Map<string, IHeldIcon>();

    /** Whether the log got an error since the last loading, because one cause can fail hundreds of icons. */
    private _hasLogged = false;

    /** Keeps the icons of the host and the log. */
    public constructor(files: IIconFiles, log: (error: unknown) => void) {
        this._files = files;
        this._log = log;
    }

    /** What the app knows of the icon with the name now. */
    public StateOf(name: string): IconState {
        return this._icons.get(name)?.State ?? _reading;
    }

    /** Reads the icon unless it is in memory, and calls the function after each change until the returned call. */
    public Follow(name: string, changed: () => void): () => void {
        const icon = this._icons.get(name) ?? this.Add(name);
        icon.Watchers.add(changed);
        return () => {
            icon.Watchers.delete(changed);

            if (icon.Watchers.size === 0) {
                this.Release(name, icon);
            }
        };
    }

    /** Shows the icon as missing, unless it has another picture by now. */
    public Refuse(name: string, address: string): void {
        const icon = this._icons.get(name);
        const state = icon?.State;

        if (icon !== undefined && state?.Kind === "Read" && state.Address === address) {
            this.LogFirst(new Error(`The browser cannot draw the icon ${name}.`));
            this.Change(icon, _missing);
        }
    }

    /**
     * Forgets every icon that nothing shows and reads the others anew, because a loading can have replaced them. Each
     * of these keeps its picture until the app has read the new one.
     */
    public Renew(): void {
        this._hasLogged = false;
        [...this._icons].forEach(([name, icon]) => {
            if (icon.Watchers.size === 0) {
                this.Drop(name, icon);
            } else {
                this.Load(name, icon);
            }
        });
    }

    /** Takes the icon into memory and begins to read it. */
    private Add(name: string): IHeldIcon {
        const icon: IHeldIcon = { State: _reading, Reads: 0, Watchers: new Set() };
        this._icons.set(name, icon);
        this.Load(name, icon);
        return icon;
    }

    /** Puts the icon that nothing shows any more behind the others, and drops the first ones over the limit. */
    private Release(name: string, icon: IHeldIcon): void {
        this._icons.delete(name);
        this._icons.set(name, icon);
        const unused = [...this._icons].filter(([, held]) => held.Watchers.size === 0);
        unused.slice(0, -MostUnused).forEach(([oldName, held]) => {
            this.Drop(oldName, held);
        });
    }

    /** Removes the icon from memory. */
    private Drop(name: string, icon: IHeldIcon): void {
        this._icons.delete(name);
        EndPicture(icon.State);
    }

    /** Begins to read the icon. */
    private Load(name: string, icon: IHeldIcon): void {
        icon.Reads++;
        this.Take(name, icon, icon.Reads).catch(this._log);
    }

    /** Takes the picture of the icon at the end of the read, unless a newer read began or the icon left the memory. */
    private async Take(name: string, icon: IHeldIcon, read: number): Promise<void> {
        const picture = await this.PictureOf(name);

        if (icon.Reads === read && this._icons.get(name) === icon) {
            this.Change(icon, picture === null ? _missing
                : { Kind: "Read", Address: URL.createObjectURL(picture) });
        }
    }

    /** The picture of the icon, or null when the host has none or cannot read it, for which the log gets the error. */
    private async PictureOf(name: string): Promise<Blob | null> {
        try {
            return await this._files.Read(name);
        } catch (error: unknown) {
            this.LogFirst(error);
            return null;
        }
    }

    /** Gives the icon the state, tells everything that shows the icon, and ends the picture before. */
    private Change(icon: IHeldIcon, state: IconState): void {
        const { State: before } = icon;
        icon.State = state;
        icon.Watchers.forEach(changed => {
            changed();
        });
        EndPicture(before);
    }

    /** Logs the error unless the log got one since the last loading. */
    private LogFirst(error: unknown): void {
        if (!this._hasLogged) {
            this._hasLogged = true;
            this._log(error);
        }
    }
}