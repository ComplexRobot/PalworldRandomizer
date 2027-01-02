/**
 * What the system can let the app do with a settings file: read and save it, only read it, only read it because the
 * disk is full, or nothing.
 */
export const FileAccesses = ["Free", "ReadOnly", "FullDisk", "Locked"] as const;

/** What the system lets the app do with a settings file. */
export type FileAccess = (typeof FileAccesses)[number];