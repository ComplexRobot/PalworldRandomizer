import { type ReactNode, useCallback, useLayoutEffect, useRef, useState } from "react";
import { SymbolText } from "../Shared/SymbolText.tsx";
import { WatchWindow } from "../Shared/WatchWindow.ts";
import { MeasureButton } from "./MeasureButton.ts";

/** What a warning mark shows. */
interface IWarningMarkProperties {
    /** What is wrong and what the user can do. */
    readonly Text: string;
}

/** What the message of a warning mark shows and does. */
interface IWarningMessageProperties extends IWarningMarkProperties {
    /** Closes the message. */
    readonly OnClose: () => void;
}

/** The state of a popover that closes. */
const _closedState = "closed";

/** The key that closes the message. */
const _closeKey = "Escape";

/** Whether the event is a press of the key that closes the message, or a press of a pointer outside the mark. */
function Closes(event: Event, mark: Element | null | undefined): boolean {
    return event instanceof KeyboardEvent ? event.key === _closeKey
        : event.target instanceof Node && mark?.contains(event.target) !== true;
}

/**
 * The open message below the button of its mark, which it follows when the page scrolls. It lies above the page in a
 * popover, because a part of the page that scrolls would cut it off. The name of the button tells its text already.
 */
function WarningMessage(properties: IWarningMessageProperties): ReactNode {
    const { OnClose: onClose } = properties;
    const message = useRef<HTMLDivElement>(null);
    useLayoutEffect(() => {
        const shown = message.current;

        if (shown === null) {
            return undefined;
        }

        MeasureButton(shown);
        shown.togglePopover();
        return WatchWindow(["scroll", "resize"], () => {
            MeasureButton(shown);
        });
    }, []);

    // Listens before the browser shows the message, so that no early press of Escape gets lost.
    useLayoutEffect(() => WatchWindow(["keydown", "pointerdown"], event => {
        if (Closes(event, message.current?.parentElement)) {
            onClose();
        }
    }), [onClose]);
    return <div className="warning-message" popover="manual" aria-hidden="true" ref={message}
        onBeforeToggle={event => {
            if (event.newState === _closedState) {
                onClose();
            }
        }}>
        {properties.Text}
    </div>;
}

/**
 * A warning sign whose message opens under the mouse, with the keyboard focus and at a tap of the finger. The message
 * closes when the mouse or the focus leaves, on Escape and at a press beside it. The mouse can go on to the message.
 */
export function WarningMark(properties: IWarningMarkProperties): ReactNode {
    const { Text: text } = properties;
    const button = useRef<HTMLButtonElement>(null);
    const [isOpen, setIsOpen] = useState(false);
    const close = useCallback(() => {
        setIsOpen(false);
    }, []);

    /** Opens the message. */
    function Open(): void {
        setIsOpen(true);
    }

    return <div className="warning-mark" onPointerEnter={Open} onPointerLeave={event => {
        if (event.pointerType !== "touch" && document.activeElement !== button.current) {
            close();
        }
    }}>
        <button type="button" className="flat-button warning-button" aria-label={text} ref={button} onFocus={Open}
            onBlur={close} onClick={Open}>
            <SymbolText Name="Warning" />
        </button>
        {isOpen && <WarningMessage Text={text} OnClose={close} />}
    </div>;
}