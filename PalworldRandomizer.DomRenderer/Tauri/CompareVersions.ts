/** Compares two versions of .NET by their numbers: negative when the first is older, and positive when it is newer. */
export function CompareVersions(first: string, second: string): number {
    return first.localeCompare(second, "en", { numeric: true });
}