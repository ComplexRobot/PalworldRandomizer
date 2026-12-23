import type { INotice } from "./INotice.ts";

/** The line between two license texts. */
const _separator = `\n\n${"-".repeat(80)}\n\n`;

/** The text of a license with the names of what it covers above it, one on a line. */
function Section(notices: readonly INotice[]): string {
    const names = [...new Set(notices.map(notice => notice.Name))].sort();
    return `${names.join("\n")}\n\n${notices[0]?.Text ?? ""}`;
}

/** What the file with the notices holds: each license text once, also when copies of it break their lines elsewhere. */
export function NoticeFile(notices: readonly INotice[]): string {
    const byText = Map.groupBy(notices, notice => notice.Text.replace(/\s+/g, " "));
    return Array.from(byText.values(), Section).sort().join(_separator);
}