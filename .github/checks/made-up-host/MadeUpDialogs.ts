import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";

/** The file dialogs of the made-up host, in which a test chooses in the place of the user. */
export class MadeUpDialogs {
    /** The path that the user chooses in each coming dialog, or null for a dialog that the user cancels. */
    private readonly _planned: (string | null)[] = [];

    /** Each dialog that the UI asked for, in their order, such as Choose Archive. */
    private readonly _asked: string[] = [];

    /** The dialogs that the UI asked for, in their order, such as Choose Archive or Choose Mappings among all files. */
    public get Asked(): readonly string[] {
        return this._asked;
    }

    /** Has the user choose what lies at the path in the next dialog that has no plan yet, or cancel it for null. */
    public Plan(path: string | null): void {
        this._planned.push(path);
    }

    /** Opens the dialog. Gives what the user chooses, or null for one without a plan, which the user cancels. */
    public async Open(asked: string, fileAt: (path: string) => IGameFile): Promise<IGameFile | null> {
        this._asked.push(asked);
        const path = this._planned.shift() ?? null;
        await Promise.resolve();
        return path === null ? null : fileAt(path);
    }
}