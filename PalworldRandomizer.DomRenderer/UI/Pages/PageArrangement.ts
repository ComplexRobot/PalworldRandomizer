import type { Arrangement } from "../Docking/Arrangement.ts";
import { PartAlone, PutAtEdge } from "../Docking/ArrangementRules.ts";
import type { Edge } from "../Docking/Edge.ts";
import type { PageName } from "./PageName.ts";
import type { PanelName } from "./PanelName.ts";

/** Where a panel of a page stands at first. */
interface IPanelStart {
    /** The name of the panel. */
    readonly Name: PanelName;

    /** The edge at which the panel stands, beside the main part and the panels before it in the list. */
    readonly Edge: Edge;

    /** The share that the panel takes of the width or height that it divides with them. */
    readonly Share: number;
}

/** The name of the main part of each page. */
export const MainPartName = "Main";

/** The list of categories, which two pages have. */
const _categories: IPanelStart = { Name: "Categories", Edge: "Left", Share: 0.2 };

/** The panels of each page, from the main part outward. */
const _panels: Readonly<Record<PageName, readonly IPanelStart[]>> = {
    NewTab: [],
    RandomizerSettings: [_categories],
    RandomizerGenerate: [
        { Name: "GenerationStatus", Edge: "Top", Share: 0.25 },
        { Name: "Results", Edge: "Right", Share: 0.25 },
    ],
    SpawnEditor: [{ Name: "SpawnAreas", Edge: "Left", Share: 0.2 }],
    Settings: [_categories],
};

/** The arrangement of the page before the user changes it. */
export function FirstArrangement(page: PageName): Arrangement {
    return _panels[page].reduce((arrangement, panel) => PutAtEdge(arrangement, panel.Name, panel.Edge, panel.Share),
        PartAlone(MainPartName));
}