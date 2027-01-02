import { IsObject } from "../../made-up-host/IsObject.ts";
import { Overlap } from "./Boxes.ts";
import { Found } from "./Found.ts";
import {
    Button, Category, InPage, IsShown, Main, NameOf, Need, Page, PageButton, Shown, ShownAs, TextOf,
} from "./Looks.ts";
import { ByScript } from "./Press.ts";
import { RandomizerFile } from "./SavedFiles.ts";
import type { TestApp } from "./TestApp.ts";
import { Words } from "./Texts.ts";
import { See } from "./Waiting.ts";

/** The control of a setting. */
type SettingControl = HTMLInputElement | HTMLSelectElement;

/** The names of the categories of the randomizer, as their texts have them. */
export const RandomizerCategories = ["AreaSelections", "AreaGroupType", "SpawnGroupSettings", "Probability",
    "PossiblePalSpawns", "LevelAdjustment", "IndividualCountMultiplier", "AdditionalSettings"] as const;

/** The part of the page in use that shows the category in use. */
export function CategoryPart(): HTMLElement {
    return Need(".randomizer-category", Page());
}

/** The first element of the category that the selector finds and that has the label of the setting. */
function WithLabel(selector: string, name: string): HTMLElement {
    return Found(() => Shown(selector, CategoryPart()).find(element =>
        TextOf(element.querySelector(".setting-label")) === Words(`${name}SettingName`)) ?? null,
    `${selector} of ${name}`);
}

/** The controls of the settings that show. */
export function SettingControls(): readonly SettingControl[] {
    return Shown(".switch, .number-box, .select-box, .option-button", CategoryPart())
        .filter(control => control instanceof HTMLInputElement || control instanceof HTMLSelectElement);
}

/** A look for the control of the setting, or for the one with the name of its part, such as Minimum. */
export function Setting(name: string, part: string | null = null): () => SettingControl | null {
    return () => {
        const label = Words(`${name}SettingName`);
        const wanted = part === null ? label : `${label}: ${Words(`${part}ControlName`)}`;
        return SettingControls().find(control => NameOf(control).replace(/ \(%\)$/, "") === wanted) ?? null;
    };
}

/** A look for the text in the control of the setting. */
export function SettingValue(name: string, part: string | null = null): () => string | undefined {
    return () => Setting(name, part)()?.value;
}

/** A look for whether the switch or the option of the setting is on. */
export function IsOn(name: string, part: string | null = null): () => boolean | undefined {
    return () => {
        const control = Setting(name, part)();
        return control instanceof HTMLInputElement ? control.checked : undefined;
    };
}

/** The row around the control of the setting. */
export function RowOf(name: string): HTMLElement {
    return WithLabel(".setting-row", name);
}

/** A look for the button that shows the whole description of the setting or cuts it. */
export function DescriptionButton(name: string): () => HTMLElement | null {
    return () => RowOf(name).querySelector<HTMLElement>(".description-button");
}

/** A look for the long description of the setting. */
export function Description(name: string): () => HTMLElement | null {
    return () => RowOf(name).querySelector<HTMLElement>(".long-description");
}

/** A look for what the app saved of the setting, as JSON. */
export function SavedValue(app: TestApp, name: string): () => string | undefined {
    return () => {
        const { Values: values } = app.Saved(RandomizerFile);
        return IsObject(values) ? JSON.stringify(values[name]) : undefined;
    };
}

/** Opens the category of the page in use, whose list first opens from its strip when the page is small. */
export async function OpenCategory(app: TestApp, name: string, press = ByScript(app)): Promise<void> {
    if (InPage(".panel-strip")() !== null) {
        await press(InPage(".panel-strip"));
    }

    await press(Button(`${name}CategoryName`));
    await See(Category, Words(`${name}CategoryName`));
}

/** Opens the settings of the randomizer and the category. */
export async function OpenRandomizer(app: TestApp, category: string, press = ByScript(app)): Promise<void> {
    await app.Step("the settings of the randomizer", async () => {
        await press(PageButton("RandomizerSettings"));
        await See(() => Shown(".randomizer-category", Page()).length, 1);
        await OpenCategory(app, category, press);
    });
}

/** The group of members of the setting. */
export function Group(name: string): HTMLElement {
    return WithLabel(".member-group", name);
}

/** A look for the button that opens the group of the setting. */
export function GroupButton(name: string): () => HTMLElement | null {
    return () => Group(name).querySelector<HTMLElement>(".group-button");
}

/** The tiles of the open groups. */
export function Tiles(): readonly HTMLButtonElement[] {
    return ShownAs(HTMLButtonElement, ".member-tile", CategoryPart());
}

/** Whether the tile shows the loaded picture of its icon. */
export function HasPicture(tile: Element): boolean {
    return (tile.querySelector<HTMLImageElement>(".member-icon img")?.naturalWidth ?? 0) > 0;
}

/** The titles of the tiles of the open groups. */
export function Titles(): string {
    return Tiles().map(tile => TextOf(tile.querySelector(".member-title"))).join(" | ");
}

/** A look for the tile with the title, or for that with the symbol. */
export function Tile(name: string): () => HTMLButtonElement | null {
    return () => Tiles().find(tile => [".member-title", ".member-symbol"]
        .some(part => TextOf(tile.querySelector(part)) === name)) ?? null;
}

/** Whether the switch or the tile is on, off or mixed. */
export function StateOf(control: Element | null): string {
    if (control instanceof HTMLInputElement) {
        return control.indeterminate ? "mixed" : control.checked ? "on" : "off";
    }

    const state = control?.getAttribute("aria-checked");
    return state === "true" ? "on" : state === "false" ? "off" : state ?? "missing";
}

/** Whether some of the element lies in the part of the page that shows. */
export function ShowsSome(element: Element): boolean {
    return Overlap(element.getBoundingClientRect(), Main().getBoundingClientRect());
}

/** Whether the element lies whole in the part of the page that shows, up to the distance from its edges. */
export function IsInView(element: Element, distance = 0): boolean {
    return AllInView([element], distance).length === 1;
}

/** Those of the elements that lie in the part of the page that shows, up to the distance from its edges. */
export function AllInView<T extends Element>(elements: readonly T[], distance = 0): readonly T[] {
    const area = Main().getBoundingClientRect();
    return elements.filter(element => {
        const box = element.getBoundingClientRect();
        return box.top >= area.top - distance - 1 && box.bottom <= area.bottom + distance + 1 && IsShown(element);
    });
}