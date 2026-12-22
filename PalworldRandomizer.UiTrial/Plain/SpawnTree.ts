import { elementScroll, observeElementOffset, observeElementRect, Virtualizer } from "@tanstack/virtual-core";
import * as treeView from "@zag-js/tree-view";
import { normalizeProps, spreadProps } from "@zag-js/vanilla";
import { Filtered, FirstLocked, FirstSet, MakeAreas, NodesById, SwitchOf, Toggled, type IAreaNode } from "../Shared/Areas.ts";
import { Control, NextId } from "./General/Control.ts";
import { KeyedList, type IRow } from "./General/KeyedList.ts";
import { Make } from "./General/Make.ts";
import type { Scope } from "./General/Scope.ts";

const _rowHeight = 30;
const _root = MakeAreas();
const _nodes = NodesById(_root);

/** The calls of the tree of Zag. */
type TreeApi = treeView.Api<never, IAreaNode>;

/** A row on the screen: its node, its place among the nodes and its distance from the top. */
interface ITreeRow {
    readonly node: IAreaNode;
    readonly indexPath: number[];
    readonly top: number;
}

/** The search box over the tree of the areas, with a switch on each row. */
export function SpawnTree(scope: Scope): HTMLElement {
    let on = FirstSet(_root);
    let locked = FirstLocked(_root);
    let expanded = ["Overworld"];
    let text = "";
    const search = Make("input", "search", { "type": "search", "placeholder": "Search areas",
        "aria-label": "Search areas", "data-control": "search" });
    const holder = Make("div", "tree-holder", { role: "presentation" });
    const scroller = Make("div", "tree", {}, holder);
    const tree = new Control<TreeApi>(scope, treeView.machine, {
        id: NextId(),
        collection: Collection(),
        expandedValue: expanded,
        onExpandedChange: (details: { expandedValue: string[] }) => {
            expanded = details.expandedValue;
            Refresh();
        },
        scrollToIndexFn: (details: { index: number }) => {
            virtualizer.scrollToIndex(details.index, { align: "auto" });
            virtualizer._willUpdate();
            DrawRows();
        },
    }, service => treeView.connect(service, normalizeProps) as unknown as TreeApi);
    const rows = new KeyedList<ITreeRow>(holder, row => MakeRow(row.node));
    const virtualizer = new Virtualizer<HTMLElement, HTMLElement>(VirtualizerOptions(0));

    /** The tree of the areas that the search finds. */
    function Collection(): unknown {
        return treeView.collection<IAreaNode>({ nodeToValue: node => node.id, nodeToString: node => node.name,
            rootNode: Filtered(_root, text) });
    }

    /** The settings of the long list with the number of its rows. */
    function VirtualizerOptions(count: number): ConstructorParameters<typeof Virtualizer<HTMLElement, HTMLElement>>[0] {
        return { count, getScrollElement: () => scroller, estimateSize: () => _rowHeight, overscan: 8,
            observeElementRect, observeElementOffset, scrollToFn: elementScroll, onChange: DrawRows };
    }

    /** Hands the tree what the search finds and what is open. */
    function Refresh(): void {
        const collection = Collection() as { rootNode: IAreaNode };
        tree.Set({ collection, expandedValue: text.trim() === "" ? expanded
            : (collection.rootNode.children ?? []).map(node => node.id) });
        tree.Draw();
    }

    /** Draws the rows that are on the screen. */
    function DrawRows(): void {
        const visible = tree.Api.getVisibleNodes();
        virtualizer.setOptions(VirtualizerOptions(visible.length));
        virtualizer._willUpdate();
        holder.style.height = `${String(virtualizer.getTotalSize())}px`;
        rows.Show(virtualizer.getVirtualItems().flatMap(item => {
            const row = visible[item.index];
            return row === undefined ? [] : [[row.node.id, { ...row, top: item.start }] as const];
        }));
    }

    /** Turns the areas of the row on or off, also those that the search hides. */
    function Toggle(id: string): void {
        const node = _nodes.get(id);

        if (node !== undefined) {
            on = Toggled(node, on);
            DrawRows();
        }
    }

    /** Locks or unlocks the areas of the row, also those that the search hides. */
    function ToggleLock(id: string): void {
        const node = _nodes.get(id);

        if (node !== undefined) {
            locked = Toggled(node, locked);
            DrawRows();
        }
    }

    /** Makes the row of a category or an area. */
    function MakeRow(first: IAreaNode): IRow<ITreeRow> {
        const isBranch = first.children !== undefined;
        const name = Make("span", "", {}, first.name);
        const arrow = Make("div", "arrow", {}, "\u203a");
        const toggle = Make("span", "switch", { "role": "checkbox", "aria-label": first.name,
            "data-control": `switch-${first.id}` });
        const lock = Make("span", "switch lock", { "role": "checkbox", "aria-label": `Lock ${first.name}`,
            "data-control": `lock-${first.id}` });
        const line = Make("div", isBranch ? "tree-line" : "tree-line leaf", {},
            ...isBranch ? [arrow] : [], name, toggle, lock);
        const branch = isBranch ? Make("div", "", {}, line) : line;
        const element = Make("div", "tree-row", { "role": "presentation", "data-row": first.id }, branch);
        toggle.addEventListener("click", event => {
            event.stopPropagation();
            Toggle(first.id);
        });
        lock.addEventListener("click", event => {
            event.stopPropagation();
            ToggleLock(first.id);
        });
        return {
            element,
            Update({ node, indexPath, top }): void {
                const api = tree.Api;
                const place = { node, indexPath };
                element.style.transform = `translateY(${String(top)}px)`;
                toggle.setAttribute("aria-checked", SwitchOf(_nodes.get(node.id) ?? node, on));
                lock.setAttribute("aria-checked", SwitchOf(_nodes.get(node.id) ?? node, locked));

                if (isBranch) {
                    spreadProps(branch, api.getBranchProps(place));
                    spreadProps(line, api.getBranchControlProps(place));
                    spreadProps(arrow, api.getBranchIndicatorProps(place));
                    spreadProps(name, api.getBranchTextProps(place));
                } else {
                    spreadProps(line, api.getItemProps(place));
                    spreadProps(name, api.getItemTextProps(place));
                }
            },
            Close(): void {
                // The row has nothing to undo.
            },
        };
    }

    const element = Make("div", "tree-panel", {}, search, tree.Part(Make("div", "tree-root", {}, scroller),
        api => api.getRootProps()));
    tree.Part(scroller, api => ({ ...api.getTreeProps() as object, "aria-label": "Spawn areas",
        "aria-labelledby": undefined, "data-control": "tree" }));
    tree.OnChange(DrawRows);
    search.addEventListener("input", () => {
        text = search.value;
        Refresh();
    });
    scroller.addEventListener("keydown", event => {
        const row = (event.target as Element).closest("[data-row]")?.getAttribute("data-row");

        if (event.key === " " && row != null) {
            event.preventDefault();
            event.stopPropagation();
            (event.shiftKey ? ToggleLock : Toggle)(row);
        }
    }, true);
    requestAnimationFrame(() => {
        tree.Start();
        scope.Add(virtualizer._didMount());
        DrawRows();
    });
    scope.Add(() => {
        rows.Close();
    });
    return element;
}
