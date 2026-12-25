/**
 * Why an installation of .NET failed: Microsoft's server was not reached or fell silent, it did not offer the file or
 * offered one that cannot be unpacked, the file does not have the hash that Microsoft publishes, the disk is full, the
 * files could not be saved, or the newest .NET was installed and does not work.
 */
export type DotNetFailure = "NoConnection" | "BadAnswer" | "WrongHash" | "FullDisk" | "NotSaved" | "Unusable";