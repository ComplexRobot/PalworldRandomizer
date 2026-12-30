import type { ISettingsStorage } from "../../../PalworldRandomizer.DomRenderer/UI/Host/ISettingsStorage.js";

/** What the system does with a settings file: it lets the app save it, only read it, or do neither. */
type FileAccess = "Free" | "ReadOnly" | "Locked";

/** The folder of the made-up desktop app with its settings files. */
export class MadeUpStorage {
    /** The text of each file by its name. */
    private readonly _texts: Map<string, string>;

    /** What the system does with each file, if not everything. */
    private readonly _access = new Map<string, FileAccess>();

    /** Starts with the texts by the names of their files. */
    public constructor(texts: Readonly<Record<string, string>>) {
        this._texts = new Map(Object.entries(texts));
    }

    /** The saved text of the file, or null when nothing is saved. */
    public TextOf(name: string): string | null {
        return this._texts.get(name) ?? null;
    }

    /** Saves the text, as another copy of the app does. */
    public Save(name: string, text: string): void {
        this._texts.set(name, text);
    }

    /** Has the system let the app save the file, only read it, or do neither, from now on. */
    public SetAccess(name: string, access: FileAccess): void {
        this._access.set(name, access);
    }

    /** The file as the UI gets it. */
    public File(name: string): ISettingsStorage {
        return {
            /** Gives the saved text, unless the system refuses that. */
            Read: async () => {
                await Promise.resolve();
                this.Require(name, ["Free", "ReadOnly"]);
                return this.TextOf(name);
            },

            /** Saves what the function makes of the text. Keeps the old text when the system or the function fails. */
            Change: async change => {
                await Promise.resolve();
                this.Require(name, ["Free"]);
                this.Save(name, change(this.TextOf(name)));
            },
        };
    }

    /** Throws unless the system does with the file one of what the list says. */
    private Require(name: string, allowed: readonly FileAccess[]): void {
        const access = this._access.get(name) ?? "Free";

        if (!allowed.includes(access)) {
            throw new Error(`The system refuses the file ${name} (made up).`);
        }
    }
}