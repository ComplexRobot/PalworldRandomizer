import { plantedFault } from "./Faults.ts";

/** A category of spawn areas with its areas, or a single area, as a node of the tree. */
export interface IAreaNode {
    /** The value that identifies the node. */
    readonly id: string;

    /** The text that the tree shows. */
    readonly name: string;

    /** The areas of a category; none for a single area. */
    readonly children?: IAreaNode[];
}

/** The state of a switch, which is mixed on a category with some of its areas on. */
export type SwitchState = "true" | "false" | "mixed";

/** The areas that a switch column has on, by their ids. */
export type AreaSet = ReadonlySet<string>;

/** The categories of the spawn editor with the number of areas in each, 433 in all. */
const _categories: readonly (readonly [string, string, number])[] = [
    ["Overworld", "plain", 180],
    ["Dungeon", "dungeon", 90],
    ["Overworld Boss", "field_boss", 60],
    ["Dungeon Boss", "dungeon_boss", 35],
    ["Eggs", "egg", 25],
    ["Cages", "cage", 18],
    ["Human Bosses (Mono)", "human_mono", 15],
    ["Human Bosses (Squad)", "human_squad", 10],
];

/** The words that the names of the areas go through in turn. */
const _places = ["grass", "volcano", "desert", "snow", "forest", "island", "ruin", "coast", "swamp"];

/** Makes the root of the tree with every category and area. */
export function MakeAreas(): IAreaNode {
    const children = _categories.map(([name, prefix, count]) => ({
        id: name,
        name,
        children: Array.from({ length: count }, (_, index) => {
            const area = `${String(index + 1)}_${prefix}_${_places[index % _places.length] ?? ""}`;
            return { id: area, name: area };
        }),
    }));
    return { id: "root", name: "", children };
}

/** The ids of the areas that the node holds, or its own when it is an area. */
export function AreaIds(node: IAreaNode): string[] {
    return node.children?.map(child => child.id) ?? [node.id];
}

/** The state of the switch of the node: that of its areas when they agree, else mixed. */
export function SwitchOf(node: IAreaNode, on: AreaSet): SwitchState {
    const ids = AreaIds(node);
    const count = ids.filter(id => on.has(id)).length;
    return count === 0 ? "false" : count === ids.length ? "true" : plantedFault === "mixed" ? "false" : "mixed";
}

/** The set after a press of the switch of the node, which turns all its areas on unless they all are. */
export function Toggled(node: IAreaNode, on: AreaSet): AreaSet {
    const ids = AreaIds(node);
    const next = new Set(on);

    if (SwitchOf(node, on) === "true") {
        ids.forEach(id => next.delete(id));
    } else {
        ids.forEach(id => next.add(id));
    }

    return next;
}

/** The areas that are on at the start: every third one, so that each category is mixed, and all eggs. */
export function FirstSet(root: IAreaNode): AreaSet {
    return new Set((root.children ?? []).flatMap(category =>
        AreaIds(category).filter((_, index) => category.id === "Eggs" || index % 3 === 0)));
}

/** The areas that are locked at the start: the first two of each category. */
export function FirstLocked(root: IAreaNode): AreaSet {
    return new Set((root.children ?? []).flatMap(category => AreaIds(category).slice(0, 2)));
}

/** The tree with only the areas whose name holds the text, and without the categories that have none. */
export function Filtered(root: IAreaNode, text: string): IAreaNode {
    const wanted = text.trim().toLowerCase();

    if (wanted === "") {
        return root;
    }

    const children = (root.children ?? []).map(category => ({
        ...category,
        children: (category.children ?? []).filter(area => area.name.toLowerCase().includes(wanted)),
    })).filter(category => category.children.length > 0);
    return { ...root, children };
}

/** The nodes of the root by their ids, with every area of each category. */
export function NodesById(root: IAreaNode): ReadonlyMap<string, IAreaNode> {
    return new Map((root.children ?? []).flatMap(category => [category, ...category.children ?? []])
        .map(node => [node.id, node]));
}
