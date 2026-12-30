import type { DotNetObstacle } from "../../../PalworldRandomizer.DomRenderer/UI/Host/DotNetObstacle.js";
import type { KeptFiles } from "./KeptFiles.ts";
import type { MadeUpItem } from "./MadeUpItem.ts";
import type { MadeUpSystem } from "./MadeUpSystem.ts";

/** What the made-up host finds at the start of the app. */
export interface IMadeUpStart {
    /** Where the host pretends to run. The user agent of the page has to tell the same. */
    readonly System: MadeUpSystem;

    /**
     * The text of each settings file of the desktop app by its name, such as Setup.json. The browser version keeps
     * its settings in the storage of the page itself.
     */
    readonly SettingsFiles?: Readonly<Record<string, string>>;

    /** What lies at each path outside of the app. */
    readonly Disk?: Readonly<Record<string, MadeUpItem>>;

    /** The path of each game file that Chromium remembers. The desktop app has them in Setup.json. */
    readonly KeptFiles?: KeptFiles;

    /**
     * Whether the user let Chromium read these files on every visit. Otherwise the page has to ask for the permission
     * during a click.
     */
    readonly IsPermitted?: boolean;

    /** Whether the user clicked just now. The browser that shows the page tells it unless a test does. */
    readonly IsClicked?: () => boolean;

    /**
     * Whether .NET runs at once, starts and waits for a call of the test, or cannot run in the browser for a reason.
     * It runs at once unless a test says otherwise.
     */
    readonly DotNet?: "Running" | "Starting" | DotNetObstacle;
}