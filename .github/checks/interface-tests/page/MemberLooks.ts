import { Named, NeedAs, Shown, TextOf } from "./Looks.ts";
import { CategoryPart, Group, GroupButton, StateOf } from "./SettingRows.ts";
import type { TestApp } from "./TestApp.ts";
import { Words } from "./Texts.ts";
import { See } from "./Waiting.ts";

/** A look for the element of the lists that the selector finds. */
export function Tool(selector: string): () => HTMLElement | null {
    return () => Shown(selector, CategoryPart())[0] ?? null;
}

/** A look for the switch of the group. */
export function GroupSwitch(name: string): () => HTMLInputElement | null {
    return () => Group(name).querySelector<HTMLInputElement>(".switch");
}

/** A look for whether the group is on, off or mixed. */
export function GroupState(name: string): () => string {
    return () => StateOf(GroupSwitch(name)());
}

/** The names of the open groups, as the user reads them. */
export function OpenGroups(): string {
    return Shown(".member-group", CategoryPart())
        .filter(group => group.querySelector(".group-button")?.ariaExpanded === "true")
        .map(group => TextOf(group.querySelector(".setting-label"))).join(" | ");
}

/** The names of the settings as OpenGroups gives them. */
export function GroupNames(...names: readonly string[]): string {
    return names.map(name => Words(`${name}SettingName`)).join(" | ");
}

/** Opens the group or closes it. */
export async function PressGroup(app: TestApp, name: string, isOpen = true,
    press = (target: () => HTMLElement | null) => app.Jump(target)): Promise<void> {
    await press(GroupButton(name));
    await See(() => GroupButton(name)()?.ariaExpanded, String(isOpen));
}

/** A look for the value of the filters with the word. */
export function FilterValue(word: string): () => HTMLElement | null {
    return () => Shown(".filter-value", CategoryPart()).find(value => TextOf(value.lastChild?.parentElement) === word)
        ?? null;
}

/** A look for the button that removes the active filter at the place. */
export function ActiveFilter(place: number): () => HTMLElement | null {
    return () => Shown(".active-filter", CategoryPart())[place] ?? null;
}

/** What the active filters say, without the words about their removal. */
export function ActiveFilters(): string {
    return Shown(".active-filter", CategoryPart())
        .map(filter => (filter.ariaLabel ?? "").replace(Words("RemoveFilterName", ""), "")).join(" | ");
}

/** The tick box for all members that show: its name and its state. */
export function ShownSwitch(): string {
    const box = NeedAs(HTMLButtonElement, ".shown-switch", CategoryPart());
    const tooltip = box.ariaLabel === box.title ? "" : " with another tooltip";
    return `${box.ariaLabel ?? ""}${tooltip} ${StateOf(box)}${box.disabled ? " disabled" : ""}`;
}

/** Shows the filters or hides them. */
export async function ShowFilters(app: TestApp, isShown = true,
    press = (target: () => HTMLElement | null) => app.Jump(target)): Promise<void> {
    if (Shown(".filter-panel").length > 0 !== isShown) {
        await press(Tool(".filter-button"));
        await See(() => Shown(".filter-panel").length > 0, isShown);
    }
}

/** A look for the box of the search in the lists. */
export function MemberSearch(): HTMLInputElement {
    return NeedAs(HTMLInputElement, ".search-box", CategoryPart());
}

/** Puts the text into the search of the lists. */
export async function Search(app: TestApp, text: string): Promise<void> {
    await app.Click(MemberSearch);
    MemberSearch().select();
    await app.Put(text);
    await See(() => MemberSearch().value, text);
}

/** A look for the button that empties the search. */
export function ClearSearch(): HTMLElement | null {
    return Named(Words("ClearSearchName"), "button")();
}