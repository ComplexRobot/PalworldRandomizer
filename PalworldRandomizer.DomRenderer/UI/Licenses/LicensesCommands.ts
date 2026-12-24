import { createStore, type StoreApi } from "zustand/vanilla";
import { ErrorText } from "../../Renderer/ErrorText.ts";
import type { ErrorLog } from "../Host/ErrorLog.js";
import type { ILicensesCommands } from "./ILicensesCommands.ts";
import type { INoticesState } from "./INoticesState.ts";

/** The state without licenses, before a load and while one runs. */
const _notLoaded: INoticesState = { Text: null, HasFailed: false };

/** The licenses of everything of others that the app ships, which load once for the whole app. */
export class LicensesCommands implements ILicensesCommands {
    /** What the app has of the licenses. */
    private readonly _store: StoreApi<INoticesState> = createStore<INoticesState>(() => _notLoaded);

    /** Loads the text of the licenses. */
    private readonly _load: () => Promise<string>;

    /** The log that gets the reason of a failed load. */
    private readonly _errorLog: ErrorLog;

    /** Whether a load runs. */
    private _isLoading = false;

    /** Keeps the function that loads the text and the log. */
    public constructor(load: () => Promise<string>, errorLog: ErrorLog) {
        this._load = load;
        this._errorLog = errorLog;
    }

    /** What the app has of the licenses, which only the command changes. */
    public get State(): ILicensesCommands["State"] {
        return this._store;
    }

    /** Loads the licenses, also after a load that failed. Does nothing when they are loaded or a load runs. */
    public Load(): void {
        if (this._isLoading || this._store.getState().Text !== null) {
            return;
        }

        this._isLoading = true;
        this._store.setState(_notLoaded);
        this._load().then(text => {
            this._store.setState({ Text: text, HasFailed: false });
        }).catch((error: unknown) => {
            this.ShowFailure();
            this._errorLog.ReportError(ErrorText(error));
        }).catch(() => {
            this.ShowFailure();
        }).finally(() => {
            this._isLoading = false;
        });
    }

    /** Shows that the licenses did not load, also when the error log does not take the reason. */
    private ShowFailure(): void {
        this._store.setState({ Text: null, HasFailed: true });
    }
}