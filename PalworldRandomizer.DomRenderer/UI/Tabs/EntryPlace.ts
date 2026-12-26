/**
 * The place of the entry in the strip, or -1 without an entry. It is also that of the tab of the entry in
 * ITabState.Tabs, and the plus comes last.
 */
export function EntryPlace(entry: Element | null): number {
    return Array.from(entry?.parentElement?.children ?? []).findIndex(other => other === entry);
}