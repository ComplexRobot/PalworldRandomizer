import { IconDatabaseName } from "../../../../PalworldRandomizer.DomRenderer/Browser/IconDatabaseName.ts";
import { IconStoreName } from "../../../../PalworldRandomizer.DomRenderer/Browser/IconStoreName.ts";

/** The names that a test and its code in the page both need. That code uses no module, so it reads window.PageNames. */
export const PageNames = {
    /** The name of the database of the icons, and of its part that holds them. */
    IconDatabase: IconDatabaseName,
    IconStore: IconStoreName,

    /**
     * The name of the database of the remembered files, and of its part that holds them. They do not come from the app,
     * because the users of an app with other names lose the files that their browser remembers.
     */
    HandleDatabase: "Palworld-Randomizer",
    HandleStore: "GameFiles",

    /** What StoredIcons gives in the place of a width for a file that is no picture. */
    NoPicture: "no picture",

    /** The text of the error with which BlockDatabases refuses a database. */
    BlockedDatabase: "The test blocks the database.",

    /** The start of each line that NoteLoads writes to the console. */
    LoadMark: "test-load",

    /** The key in the local storage that makes AskForFiles ask the user. */
    AskingKey: "test-asks",

    /** The id of the file input that AddPicker adds. */
    Picker: "test-picker",

    /** The files whose contents RefuseFile refuses: always, and once the browser gives the page the remembered file. */
    RefusedFile: "Refused.pak",
    LaterRefusedFile: "RefusedLater.pak",
} as const;