import { plantedFault } from "./Faults.ts";

/** The panels of the page, by the ids that the docking libraries keep. */
export type PanelId = "areas" | "editor" | "status" | "results" | "controls";

/** A side of the page. */
export type Side = "left" | "right" | "top" | "bottom";

/** The title of each panel. */
export const panelTitles: Readonly<Record<PanelId, string>> = {
    areas: "Spawn areas",
    editor: "green_A_SheepBall",
    status: "Generation status",
    results: "Results",
    controls: "Level adjustment",
};

/** The ids of all panels. */
export const panelIds = Object.keys(panelTitles) as PanelId[];

/** The sides of the page with the words for them. */
export const sides: readonly (readonly [Side, string])[] = [
    ["left", "Dock left"], ["right", "Dock right"], ["top", "Dock top"], ["bottom", "Dock bottom"],
];

/** Moves the panels for the keyboard and the menus of the page. */
export interface IPanelMover {
    /** Docks the panel at the side of the page over its whole length. */
    Dock(panel: PanelId, side: Side): void;

    /** Hides the panel as a tab of the strip at the nearer of the left and the right side. */
    Hide(panel: PanelId): void;
}

/** The side of the page, left or right, that the element lies nearer to. */
export function NearerSide(element: Element | null): "left" | "right" {
    const bounds = element?.getBoundingClientRect();
    return bounds !== undefined && bounds.left + bounds.width / 2 < window.innerWidth / 2 ? "left" : "right";
}

/** Gives the tab of the panel the keys once the docking library drew the panel in its new place. */
export function FocusTab(panel: PanelId): void {
    requestAnimationFrame(() => {
        const tabs = Array.from(document.querySelectorAll<HTMLElement>('[role="tab"]'));
        tabs.find(tab => tab.textContent.trim() === panelTitles[panel])?.focus();
    });
}

/** The key of the saved layout of the docking library. */
function LayoutKey(library: string): string {
    return `trial-layout-${library}`;
}

/** Whether the address of the page holds the word as a parameter with the value 1. */
function Asked(name: string): boolean {
    return new URLSearchParams(window.location.search).get(name) === "1";
}

/** Keeps the layout of the docking library for the next start. */
export function SaveLayout(library: string, layout: unknown): void {
    if (plantedFault !== "persist") {
        localStorage.setItem(LayoutKey(library), JSON.stringify(layout));
    }
}

/** The layout that the docking library had at the end, or null at the first start and when the address asks for one. */
export function SavedLayout(library: string): unknown {
    const saved = Asked("fresh") ? null : localStorage.getItem(LayoutKey(library));
    return saved === null ? null : JSON.parse(saved) as unknown;
}
