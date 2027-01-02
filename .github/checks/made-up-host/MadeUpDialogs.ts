import type { IGameFile } from "../../../PalworldRandomizer.DomRenderer/UI/Host/IGameFile.js";

/** The file dialogs of the made-up host, in which a test chooses in the place of the user. */
export class MadeUpDialogs {
    /** The path that the user chooses in each coming dialog, or null for a dialog that the user cancels. */
    private readonly _planned: (string | null)[] = [];

    /** Each dialog that the UI asked for, in their order, such as Choose Archive. */
    private readonly _asked: string[] = [];

    /** Whether the one dialog is open that the host opens only once at a time. */
    private _isOpen = false;

    /** Whether the user closes the next question for a permission without an answer. */
    private _refusesPermission = false;

    /** The dialogs that the UI asked for, in their order, such as Choose Archive or Choose Mappings among all files. */
    public get Asked(): readonly string[] {
        return this._asked;
    }

    /** Has the user choose what lies at the path in the next dialog that has no plan yet, or cancel it for null. */
    public Plan(path: string | null): void {
        this._planned.push(path);
    }

    /** Has the user close the next question for the permission to read files, which then stay as they are. */
    public RefusePermission(): void {
        this._refusesPermission = true;
    }

    /** Asks the user for the permission to read files. Gives whether the user allows it. */
    public AskPermission(): boolean {
        const isAllowed = !this._refusesPermission;
        this._refusesPermission = false;
        return isAllowed;
    }

    /** Opens the dialog as Open does, or gives null at once while a dialog that this opened is still open. */
    public async OpenOnce(asked: string, fileAt: (path: string) => IGameFile): Promise<IGameFile | null> {
        if (this._isOpen) {
            return null;
        }

        this._isOpen = true;

        try {
            return await this.Open(asked, fileAt);
        } finally {
            this._isOpen = false;
        }
    }

    /** Opens the dialog. Gives what the user chooses, or null for one without a plan, which the user cancels. */
    public async Open(asked: string, fileAt: (path: string) => IGameFile): Promise<IGameFile | null> {
        this._asked.push(asked);
        const path = this._planned.shift() ?? null;
        await Promise.resolve();
        return path === null ? null : fileAt(path);
    }
}