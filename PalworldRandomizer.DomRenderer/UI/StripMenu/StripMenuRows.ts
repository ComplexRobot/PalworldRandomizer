import type { Edge } from "../Docking/Edge.ts";
import type { IHostWindow } from "../Host/IHostWindow.js";
import type { IPopUpRow } from "../PopUps/IPopUpRow.ts";
import { ShortcutText } from "../Shortcuts/ShortcutText.ts";
import { DockedEdge } from "../Tabs/DockedTabs.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { ITabState } from "../Tabs/ITabState.ts";
import { IdsAfter, OpenTabs, OtherIds } from "../Tabs/TabRules.ts";
import { TabChords } from "../Tabs/TabShortcuts.ts";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { MaximizeTextName } from "../Window/MaximizeTextName.ts";

/** The shortcuts of the rows whose keys act anywhere, as the system writes them. */
type RowHints = Partial<ReturnType<typeof TabChords>>;

/** The edges of the window in the order of their rows. */
const _edges: readonly Edge[] = ["Left", "Right", "Top", "Bottom"];

/** The row with the text of the name. */
function Row(texts: Texts, name: string, act: () => void,
    changes: Omit<Partial<IPopUpRow>, "Key" | "Content" | "OnPick"> = {}): IPopUpRow {
    return { Key: name, Content: TextOf(texts, name), OnPick: act, ...changes };
}

/** The shortcuts of the rows in the desktop app, and none in a browser, which keeps these keys for itself. */
export function HintsOf(frame: IHostWindow | null, isMac: boolean, texts: Texts): RowHints {
    const { Add: add, Close: close, Restore: restore } = TabChords(isMac);
    return frame === null ? {} : {
        Add: ShortcutText(add, isMac, texts),
        Close: ShortcutText(close, isMac, texts),
        Restore: ShortcutText(restore, isMac, texts),
    };
}

/** The rows that move the open tab of the number. */
function MoveRows(tabs: ITabCommands, state: ITabState, id: number, texts: Texts): readonly IPopUpRow[] {
    const place = state.Tabs.findIndex(tab => tab.Id === id);
    const last = state.Tabs.length - 1;
    const isFirst = place === 0;
    const isLast = place === last;
    return [
        Row(texts, "MoveTabLeftRowName", () => {
            tabs.MoveBy(id, -1);
        }, { IsDisabled: isFirst, StartsGroup: true }),
        Row(texts, "MoveTabRightRowName", () => {
            tabs.MoveBy(id, 1);
        }, { IsDisabled: isLast }),
        Row(texts, "MoveTabToStartRowName", () => {
            tabs.Move(id, 0);
        }, { IsDisabled: isFirst }),
        Row(texts, "MoveTabToEndRowName", () => {
            tabs.Move(id, last);
        }, { IsDisabled: isLast }),
    ];
}

/** The rows that dock the open tab of the number at an edge of the window and bring it back to the middle. */
function DockRows(tabs: ITabCommands, state: ITabState, id: number, texts: Texts): readonly IPopUpRow[] {
    const present = DockedEdge(state, id);
    return [
        ..._edges.map((edge, place) => Row(texts, `DockTab${edge}RowName`, () => {
            tabs.Dock(id, edge);
        }, { IsDisabled: edge === present, StartsGroup: place === 0 })),
        Row(texts, "UndockTabRowName", () => {
            tabs.Undock(id);
        }, { IsDisabled: present === null }),
    ];
}

/** The rows that close the open tab of the number or the tabs beside it and leave the window where it is. */
function CloseRows(tabs: ITabCommands, state: ITabState, id: number, texts: Texts,
    hints: RowHints): readonly IPopUpRow[] {
    const others = OtherIds(state, id);
    const after = IdsAfter(state, id);
    return [
        Row(texts, "CloseTabButtonName", () => {
            tabs.Close(id, true);
        }, { StartsGroup: true, Hint: hints.Close }),
        Row(texts, "CloseOtherTabsRowName", () => {
            others.forEach(other => {
                tabs.Close(other, true);
            });
        }, { IsDisabled: others.length === 0 }),
        Row(texts, "CloseTabsToTheRightRowName", () => {
            after.forEach(other => {
                tabs.Close(other, true);
            });
        }, { IsDisabled: after.length === 0 }),
    ];
}

/**
 * The rows of the menu on the tab of the number, which is open or closed, or on the plus and the empty space without a
 * number. Each but a closed tab offers a new tab first. The one row of a closed tab brings back this tab, and the last
 * row elsewhere the one closed last. A tab that comes back leaves the window where it is.
 */
export function TabRows(tabs: ITabCommands, state: ITabState, id: number | null, texts: Texts,
    hints: RowHints): readonly IPopUpRow[] {
    const openId = OpenTabs(state).find(tab => tab.Id === id)?.Id;
    const isClosed = openId === undefined && id !== null;
    const closedId = isClosed ? id : state.ClosedIds.at(-1);
    return [
        ...isClosed ? [] : [
            Row(texts, "NewTabButtonName", () => {
                tabs.Add();
            }, { Hint: hints.Add }),
        ],
        ...openId === undefined ? [] : [
            ...MoveRows(tabs, state, openId, texts),
            ...DockRows(tabs, state, openId, texts),
            ...CloseRows(tabs, state, openId, texts, hints),
        ],
        Row(texts, "ReopenClosedTabRowName", () => {
            tabs.Restore(closedId, true);
        }, { IsDisabled: closedId === undefined || !state.ClosedIds.includes(closedId), Hint: hints.Restore }),
    ];
}

/** The rows that do what the buttons of the window do, where the UI draws these. */
export function WindowRows(frame: IHostWindow | null, isMaximized: boolean, texts: Texts): readonly IPopUpRow[] {
    return frame?.Buttons === "Drawn" ? [
        Row(texts, "MinimizeButtonName", () => {
            frame.Minimize();
        }, { StartsGroup: true }),
        Row(texts, MaximizeTextName(isMaximized), () => {
            frame.ToggleMaximized();
        }),
        Row(texts, "CloseWindowRowName", () => {
            frame.Close();
        }),
    ] : [];
}