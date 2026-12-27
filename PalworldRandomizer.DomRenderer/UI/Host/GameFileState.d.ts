/**
 * What the test found out about a game file: it passed, it cannot be read, the mapping file does not fit the archive,
 * the test did not come to the file because of the other one, or the file could not be opened.
 */
export type GameFileState = "Passed" | "Unreadable" | "OutOfDate" | "NotTested" | "Unopened";