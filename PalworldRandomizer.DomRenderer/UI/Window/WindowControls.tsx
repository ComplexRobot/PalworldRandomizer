import { type MouseEvent, type MouseEventHandler, type ReactNode, useEffect, useState } from "react";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import { IsLeftPress } from "../Shared/MouseButtons.ts";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { MaximizeButtonId } from "./MaximizeButtonId.ts";
import { MaximizeTextName } from "./MaximizeTextName.ts";

/** What the controls of the window act on. */
interface IWindowControlsProperties {
    /** The window. */
    readonly Window: IHostWindow;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the context menu of the strip on the move area and in the room behind it. */
    readonly onContextMenu: MouseEventHandler<HTMLElement>;
}

/** What a window button shows and does. */
interface IWindowButtonProperties {
    /** The id of its element, if the host looks for it. */
    readonly Id?: string;

    /** The accessible name of the button. */
    readonly Name: string;

    /** The name of its symbol. */
    readonly Symbol: SymbolName;

    /** Acts on a click. */
    readonly OnClick: () => void;
}

/** The sides and corners of the window, the sides first, so that a corner lies over the sides that it joins. */
const _edges: readonly string[] = [
    "Left", "Top", "Right", "Bottom", "Left Top", "Right Top", "Left Bottom", "Right Bottom",
];

/**
 * The handler of the move area and the room behind it, which moves the window by the left button and keeps the keyboard
 * focus where it is. It takes the mouse event, because WebKitGTK sends the first press after a drag of the window as a
 * move of the pointer when it missed the release.
 */
function MoveHandler(frame: IHostWindow): (event: MouseEvent) => void {
    return event => {
        KeepFocus(event);

        if (IsLeftPress(event)) {
            frame.StartMove(event.nativeEvent);
        }
    };
}

/** A button of the window, which leaves the keyboard focus where it is, as the buttons of a system do. */
function WindowButton(properties: IWindowButtonProperties): ReactNode {
    return <button type="button" id={properties.Id} className="window-button" aria-label={properties.Name} tabIndex={-1}
        onMouseDown={KeepFocus} onClick={properties.OnClick}>
        <SymbolText Name={properties.Symbol} />
    </button>;
}

/** The cursors over the edges of the window. */
function WindowEdges(): ReactNode {
    return _edges.map(edge => <div key={edge} className="window-edge" data-edge={edge} />);
}

/**
 * The buttons that minimize, maximize and close the window, unless the system shows its own, the move area beside them,
 * the room behind both and, where the window needs them, the cursors over its edges. While the window is maximized, the
 * button that maximizes it shows that it restores the window, and the page gets the presses at the edges.
 */
export function WindowControls(properties: IWindowControlsProperties): ReactNode {
    const { Window: frame, Texts: texts } = properties;
    const [isMaximized, setIsMaximized] = useState(false);
    useEffect(() => frame.WatchMaximized(setIsMaximized), [frame]);
    return <>
        <div className="window-button-room" role="presentation" onMouseDown={MoveHandler(frame)}
            onContextMenu={properties.onContextMenu} />
        {frame.Buttons === "Drawn" && <div className="window-buttons">
            <WindowButton Name={TextOf(texts, "MinimizeButtonName")} Symbol="Subtract" OnClick={() => {
                frame.Minimize();
            }} />
            <WindowButton Id={MaximizeButtonId} Symbol={isMaximized ? "Restore" : "Maximize"}
                Name={TextOf(texts, MaximizeTextName(isMaximized))}
                OnClick={() => {
                    frame.ToggleMaximized();
                }} />
            <WindowButton Name={TextOf(texts, "CloseWindowButtonName")} Symbol="Dismiss" OnClick={() => {
                frame.Close();
            }} />
        </div>}
        <div className="move-area" role="presentation" onMouseDown={MoveHandler(frame)}
            onContextMenu={properties.onContextMenu}>
            <SymbolText Name="ArrowMove" />
        </div>
        {frame.NeedsEdgeCursors && !isMaximized && <WindowEdges />}
    </>;
}