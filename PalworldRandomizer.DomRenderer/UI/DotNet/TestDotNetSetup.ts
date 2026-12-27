import { act } from "@testing-library/react";
import type { DotNetState } from "../Host/DotNetState.js";
import type { IDotNetSetup } from "../Host/IDotNetSetup.js";

/** An installation of .NET whose states a test tells, and which counts what the user asked for. */
export class TestDotNetSetup implements IDotNetSetup {
    /** The state that the test told last, or null before the first one. */
    private _state: DotNetState | null = null;

    /** What gets each state. */
    private readonly _watchers = new Set<(state: DotNetState) => void>();

    /** The number of tries that the user asked for. */
    public Retries = 0;

    /** The number of times that the user asked for the page. */
    public PagesOpened = 0;

    /** The address of a page. */
    public readonly DownloadPage = "https://example.com/dotnet";

    /** Hands the callback each state until the returned call, and the present one now if the test told one. */
    public Watch(changed: (state: DotNetState) => void): () => void {
        this._watchers.add(changed);

        if (this._state !== null) {
            changed(this._state);
        }

        return () => {
            this._watchers.delete(changed);
        };
    }

    /** Counts the try. */
    public Retry(): void {
        this.Retries += 1;
    }

    /** Counts the page. */
    public OpenDownloadPage(): void {
        this.PagesOpened += 1;
    }

    /** Tells each watcher the state, and React draws what follows from it. */
    public Change(state: DotNetState): void {
        this._state = state;
        act(() => {
            this._watchers.forEach(changed => {
                changed(state);
            });
        });
    }
}