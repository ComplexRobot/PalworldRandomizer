import { createTreeCollection, TreeView, useTreeView } from "@ark-ui/react/tree-view";
import { useVirtualizer } from "@tanstack/react-virtual";
import { useDeferredValue, useMemo, useRef, useState, type KeyboardEvent, type ReactNode } from "react";
import { flushSync } from "react-dom";
import { Filtered, FirstLocked, FirstSet, MakeAreas, NodesById, SwitchOf, Toggled, type IAreaNode } from "../Shared/Areas.ts";

const _rowHeight = 30;
const _root = MakeAreas();
const _nodes = NodesById(_root);

/** The search box over the tree of the areas, with a switch on each row. */
export function SpawnTree(): ReactNode {
    const [text, setText] = useState("");
    const [on, setOn] = useState(() => FirstSet(_root));
    const [locked, setLocked] = useState(() => FirstLocked(_root));
    const [expanded, setExpanded] = useState<string[]>(["Overworld"]);
    const wanted = useDeferredValue(text);
    const scroller = useRef<HTMLDivElement>(null);
    const collection = useMemo(() => createTreeCollection<IAreaNode>({
        nodeToValue: node => node.id,
        nodeToString: node => node.name,
        rootNode: Filtered(_root, wanted),
    }), [wanted]);
    const open = useMemo(() => wanted.trim() === "" ? expanded : (collection.rootNode.children ?? [])
        .map(node => node.id), [wanted, expanded, collection]);
    const tree = useTreeView({
        collection,
        expandedValue: open,
        onExpandedChange: details => {
            setExpanded(details.expandedValue);
        },
        scrollToIndexFn: details => {
            flushSync(() => {
                virtualizer.scrollToIndex(details.index, { align: "auto" });
            });
        },
    });
    const visible = tree.getVisibleNodes();
    const virtualizer = useVirtualizer({
        count: visible.length,
        getScrollElement: () => scroller.current,
        estimateSize: () => _rowHeight,
        overscan: 8,
    });

    /** Turns the areas of the row on or off, also those that the search hides. */
    function Toggle(id: string): void {
        const node = _nodes.get(id);

        if (node !== undefined) {
            setOn(Toggled(node, on));
        }
    }

    /** Locks or unlocks the areas of the row, also those that the search hides. */
    function ToggleLock(id: string): void {
        const node = _nodes.get(id);

        if (node !== undefined) {
            setLocked(Toggled(node, locked));
        }
    }

    /** Lets Space press the switch of the row with the focus, and Shift+Space its lock. */
    function PressSwitch(event: KeyboardEvent): void {
        const row = (event.target as Element).closest("[data-row]")?.getAttribute("data-row");

        if (event.key === " " && row != null) {
            event.preventDefault();
            event.stopPropagation();
            (event.shiftKey ? ToggleLock : Toggle)(row);
        }
    }

    return <div className="tree-panel">
        <input className="search" type="search" placeholder="Search areas" aria-label="Search areas"
            data-control="search" value={text} onChange={event => {
                setText(event.target.value);
            }} />
        <TreeView.RootProvider value={tree} className="tree-root">
            <TreeView.Tree ref={scroller} className="tree" aria-label="Spawn areas" data-control="tree"
                onKeyDownCapture={PressSwitch}>
                <div role="presentation" style={{ height: virtualizer.getTotalSize(), position: "relative" }}>
                    {virtualizer.getVirtualItems().map(item => {
                        const row = visible[item.index];
                        return row === undefined ? null : <div key={row.node.id} className="tree-row"
                            role="presentation" data-row={row.node.id}
                            style={{ transform: `translateY(${String(item.start)}px)` }}>
                            <TreeView.NodeProvider node={row.node} indexPath={row.indexPath}>
                                <AreaRow node={row.node} state={SwitchOf(_nodes.get(row.node.id) ?? row.node, on)}
                                    lock={SwitchOf(_nodes.get(row.node.id) ?? row.node, locked)}
                                    onToggle={Toggle} onToggleLock={ToggleLock} />
                            </TreeView.NodeProvider>
                        </div>;
                    })}
                </div>
            </TreeView.Tree>
        </TreeView.RootProvider>
    </div>;
}

/** A category or an area with its switch. */
function AreaRow({ node, state, lock, onToggle, onToggleLock }: {
    readonly node: IAreaNode;
    readonly state: string;
    readonly lock: string;
    readonly onToggle: (id: string) => void;
    readonly onToggleLock: (id: string) => void;
}): ReactNode {
    const toggle = <>
        <span className="switch" role="checkbox" aria-checked={state as "mixed"} aria-label={node.name}
            data-control={`switch-${node.id}`} onClick={event => {
                event.stopPropagation();
                onToggle(node.id);
            }} />
        <span className="switch lock" role="checkbox" aria-checked={lock as "mixed"} aria-label={`Lock ${node.name}`}
            data-control={`lock-${node.id}`} onClick={event => {
                event.stopPropagation();
                onToggleLock(node.id);
            }} />
    </>;
    return node.children === undefined
        ? <TreeView.Item className="tree-line leaf">
            <TreeView.ItemText>{node.name}</TreeView.ItemText>{toggle}
        </TreeView.Item>
        : <TreeView.Branch>
            <TreeView.BranchControl className="tree-line">
                <TreeView.BranchIndicator className="arrow">{"\u203a"}</TreeView.BranchIndicator>
                <TreeView.BranchText>{node.name}</TreeView.BranchText>{toggle}
            </TreeView.BranchControl>
        </TreeView.Branch>;
}
