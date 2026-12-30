import type { App } from "./App.ts";

/** An app that several checks use one after another. */
export interface ISharedApp {
    /** The app with a page that no check used yet. Its user chose both files of the game before. */
    NewPage(): Promise<App>;

    /** Ends the app, so that the screen is free for another one. */
    Close(): Promise<void>;
}