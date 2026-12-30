import { IconDatabaseName } from "../../../../PalworldRandomizer.DomRenderer/Browser/IconDatabaseName.ts";

/** The names that a test and its code in the page both need. That code uses no module, so it reads window.PageNames. */
export const PageNames = {
    /** The name of the database of the icons. */
    IconDatabase: IconDatabaseName,

    /** The text of the error with which BlockDatabases refuses a database. */
    BlockedDatabase: "The test blocks the database.",
} as const;