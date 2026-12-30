import type { CDPSession, Page } from "playwright-core";

/** The value of a property in the tree of the DevTools protocol, as its documentation describes it. */
declare interface ITreeValue {
    /** The value itself. */
    readonly value?: unknown;
}

/** The roles that only group or decorate what a reader reads. */
const _silentRoles: readonly string[] = ["none", "generic", "InlineTextBox", "StaticText", "LineBreak", "RootWebArea",
    "ListMarker", "presentation"];

/** The text of the value. */
function TextOf(value: ITreeValue | undefined): string {
    return typeof value?.value === "string" ? value.value.replaceAll(/\s+/g, " ").trim() : "";
}

/** The lines "role name" of the tree that Chromium itself hands to a screen reader. */
async function ReadChromium(session: CDPSession): Promise<readonly string[]> {
    const { nodes } = await session.send("Accessibility.getFullAXTree");
    return nodes.filter(node => !node.ignored && !_silentRoles.includes(TextOf(node.role)))
        .map(node => `${TextOf(node.role)} ${TextOf(node.name)}`.trim());
}

/** The lines "role name" that Playwright works out from the page by the rules for accessible names. */
async function ReadPage(page: Page): Promise<readonly string[]> {
    const snapshot = await page.locator("body").ariaSnapshot();
    return snapshot.split("\n").flatMap(line => {
        const [, role, name] = /^\s*- '?([a-z]+)(?: "((?:[^"\\]|\\.)*)")?/.exec(line) ?? [];
        return role === undefined || role === "text" ? [] : [`${role} ${(name ?? "").replaceAll("\\\"", "\"")}`.trim()];
    });
}

/** The roles and names of what the page shows, one line for each element. */
export function ReadReader(page: Page, session: CDPSession | null): Promise<readonly string[]> {
    return session === null ? ReadPage(page) : ReadChromium(session);
}