import type { PointerEvent, ReactNode } from "react";
import type { IHostWindow } from "../Host/IHostWindow.js";
import type { WindowEdge } from "../Host/WindowEdge.js";
import { LeftButton } from "../Shared/PressHandlers.ts";
import { type SymbolName, SymbolText } from "../Shared/SymbolText.tsx";
import { TextOf, type Texts } from "../Texts/Texts.ts";

/** What the controls of the window act on. */
interface IWindowControlsProperties {
    /** The window. */
    readonly Window: IHostWindow;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/** What a window button shows and does. */
interface IWindowButtonProperties {
    /** The accessible name of the button. */
    readonly Name: string;

    /** The name of its symbol. */
    readonly Symbol: SymbolName;

    /** Acts on a click. */
    readonly OnClick: () => void;
}

/** The edges that each resize handle moves, those of a side first, so that a corner lies over the sides it joins. */
const _handleEdges: readonly (readonly WindowEdge[])[] = [
    ["Left"], ["Top"], ["Right"], ["Bottom"],
    ["Left", "Top"], ["Right", "Top"], ["Left", "Bottom"], ["Right", "Bottom"],
];

/** The handler that starts the drag on a press of the left button. */
function DragHandler(start: (press: globalThis.PointerEvent) => void): (event: PointerEvent) => void {
    return event => {
        if (event.button === LeftButton) {
            start(event.nativeEvent);
        }
    };
}

/** A button of the window, which leaves the keyboard focus where it is, as the buttons of a system do. */
function WindowButton(properties: IWindowButtonProperties): ReactNode {
    return <button type="button" className="window-button" aria-label={properties.Name} tabIndex={-1}
        onMouseDown={event => {
            event.preventDefault();
        }}
        onClick={properties.OnClick}>
        <SymbolText Name={properties.Symbol} />
    </button>;
}

/**
 * The buttons that minimize, maximize and close the window, the move area beside them and the handles along the edges.
 * There are handles only where the buttons are on the right, since macOS, where they are on the left, resizes the
 * window itself.
 */
export function WindowControls(properties: IWindowControlsProperties): ReactNode {
    const { Window: frame, Texts: texts } = properties;
    return <>
        <div className="window-buttons">
            <WindowButton Name={TextOf(texts, "MinimizeButtonName")} Symbol="Subtract" OnClick={() => {
                frame.Minimize();
            }} />
            <WindowButton Name={TextOf(texts, "MaximizeButtonName")} Symbol="Maximize" OnClick={() => {
                frame.ToggleMaximized();
            }} />
            <WindowButton Name={TextOf(texts, "CloseWindowButtonName")} Symbol="Dismiss" OnClick={() => {
                frame.Close();
            }} />
        </div>
        <div className="move-area" onPointerDown={DragHandler(press => {
            frame.StartMove(press);
        })}>
            <SymbolText Name="ArrowMove" />
        </div>
        {frame.ButtonSide === "Right" && _handleEdges.map(edges => <div key={edges.join(" ")} className="resize-handle"
            data-edges={edges.join(" ")} onPointerDown={DragHandler(press => {
                frame.StartResize(press, edges);
            })} />)}
    </>;
}