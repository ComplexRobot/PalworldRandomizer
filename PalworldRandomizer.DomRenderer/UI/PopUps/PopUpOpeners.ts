import type { ButtonHTMLAttributes } from "react";

/** The attributes and handlers by which a button opens the pop-up list beside it. */
type PopUpOpener = Pick<ButtonHTMLAttributes<HTMLButtonElement>, "popoverTarget" | "onClick" | "onContextMenu">;

/**
 * What makes a click on the button open and close the pop-up list with the id. The browser does both and tells
 * assistive technology whether the list is open. The button first takes the focus, which WebKit does not give to a
 * clicked button, so that the browser gives the focus back to it when the list closes.
 */
export function OpensOnClick(listId: string): PopUpOpener {
    return {
        popoverTarget: listId,

        /** Gives the button the focus. */
        onClick(event) {
            event.currentTarget.focus();
        },
    };
}

/**
 * What makes a click on the right mouse button, or the key of the context menu, open and close the pop-up list with the
 * id, while a plain click acts. The button names the list as its popover all the same, so that the browser does not
 * take the release of the right button for a click outside the list, which would close it.
 */
export function OpensOnRightClick(listId: string, act: () => void): PopUpOpener {
    return {
        popoverTarget: listId,

        /** Gives the button the focus and acts, and keeps the browser from opening the list. */
        onClick(event) {
            event.preventDefault();
            event.currentTarget.focus();
            act();
        },

        /** Gives the button the focus and opens or closes the list in place of the context menu. */
        onContextMenu(event) {
            event.preventDefault();
            event.currentTarget.focus();
            document.getElementById(listId)?.togglePopover();
        },
    };
}