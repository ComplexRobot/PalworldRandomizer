import type { IIconFiles } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IIconFiles.js";

/** The icons that the made-up .NET saved. */
export class MadeUpIcons implements IIconFiles {
    /** The picture of each icon by its name. */
    private readonly _pictures = new Map<string, Blob>();

    /** The names of the icons that the system does not let the app read. */
    private readonly _locked = new Set<string>();

    /** Saves the picture, as a loading of the game files does. */
    public Save(name: string, picture: Blob): void {
        this._pictures.set(name, picture);
    }

    /** Has the system refuse the icon from now on. */
    public Lock(name: string): void {
        this._locked.add(name);
    }

    /** Gives the picture, or null when no icon has the name. Rejects for an icon that the system refuses. */
    public async Read(name: string): Promise<Blob | null> {
        await Promise.resolve();

        if (this._locked.has(name)) {
            throw new Error(`The system refuses the icon ${name} (made up).`);
        }

        return this._pictures.get(name) ?? null;
    }
}