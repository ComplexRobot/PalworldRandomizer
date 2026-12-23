/** The version as the title row shows it: whole, or up to its first plus sign, after which the build metadata come. */
export function VersionText(version: string): string {
    return version.replace(/\+.*/, "");
}