/**
 * What the system lets the app do with a settings file: read and save it, only read it, only read it because the disk
 * is full, or nothing.
 */
export type FileAccess = "Free" | "ReadOnly" | "FullDisk" | "Locked";