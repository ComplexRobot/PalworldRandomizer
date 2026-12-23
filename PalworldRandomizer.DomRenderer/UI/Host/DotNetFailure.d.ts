/**
 * Why an installation of .NET failed: Microsoft's server was not reached or fell silent, it did not offer the file, the
 * file does not have the hash that Microsoft publishes, the disk is full, or the files could not be saved.
 */
export type DotNetFailure = "NoConnection" | "BadAnswer" | "WrongHash" | "FullDisk" | "NotSaved";