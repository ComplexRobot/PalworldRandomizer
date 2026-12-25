import { type MouseEvent, type ReactNode, useEffect, useState } from "react";
import type { IHostWindow } from "../Host/IHostWindow.js";
import { KeepFocus } from "../Shared/KeepFocus.ts";
import { LeftButton } from "../Shared/MouseButtons.ts";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";
import { MaximizeButtonId } from "./MaximizeButtonId.ts";

/** What the controls of the window act on. */
interface IWindowControlsProperties {
    /** The window. */
    readonly Window: IHostWindow;

    /** The texts of the UI. */
    readonly Texts: Texts;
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
 * The handler of the move area, which starts to move the window on a press of the left button and leaves the keyboard
 * focus where it is. It takes the mouse event, because WebKitGTK sends no pointer event for the first press after a
 * drag of the window manager.
 */
function MoveHandler(frame: IHostWindow): (event: MouseEvent) => void {
    return event => {
        if (event.button === LeftButton) {
            event.preventDefault();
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

/**
 * The room behind the buttons of the window and the move area, which hides the rows of tabs that pass there. A
 * double-click on it does what one on the empty space of the strip does.
 */
function WindowButtonRoom(properties: Pick<IWindowControlsProperties, "Window">): ReactNode {
    return <div className="window-button-room" role="presentation" onMouseDown={KeepFocus} onDoubleClick={() => {
        properties.Window.ToggleMaximized();
    }} />;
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
        <WindowButtonRoom Window={frame} />
        {frame.Buttons === "Drawn" && <div className="window-buttons">
            <WindowButton Name={TextOf(texts, "MinimizeButtonName")} Symbol="Subtract" OnClick={() => {
                frame.Minimize();
            }} />
            <WindowButton Id={MaximizeButtonId} Symbol={isMaximized ? "Restore" : "Maximize"}
                Name={TextOf(texts, isMaximized ? "RestoreButtonName" : "MaximizeButtonName")}
                OnClick={() => {
                    frame.ToggleMaximized();
                }} />
            <WindowButton Name={TextOf(texts, "CloseWindowButtonName")} Symbol="Dismiss" OnClick={() => {
                frame.Close();
            }} />
        </div>}
        <div className="move-area" role="presentation" onMouseDown={MoveHandler(frame)}>
            <SymbolText Name="ArrowMove" />
        </div>
        {frame.NeedsEdgeCursors && !isMaximized && <WindowEdges />}
    </>;
}