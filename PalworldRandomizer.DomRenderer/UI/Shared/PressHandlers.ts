import { IsByPointer } from "../../Renderer/PointerClicks.ts";

/** The value of button of a mouse event for the left button. */
export const LeftButton = 0;

/**
 * The handlers of a button that acts once on the press of the left mouse button, and not on its release. The keyboard
 * clicks the button without a press. Assistive technology does so too, or it first dispatches a press that counts no
 * clicks. In Chromium the click that follows such a press counts one, as that of the mouse does.
 */
export class PressHandlers {
    /** Whether the last press on the button was one of the left mouse button, which the button acted on. */
    private _actedOnPress = false;

    /** Acts on a press of the left mouse button. */
    public OnMouseDown(event: MouseEvent, act: () => void): void {
        this._actedOnPress = event.button === LeftButton && IsByPointer(event);

        if (this._actedOnPress) {
            act();
        }
    }

    /** Acts on a click, except on the one that ends a press which the button acted on. */
    public OnClick(event: MouseEvent, act: () => void): void {
        if (!this._actedOnPress || !IsByPointer(event)) {
            act();
        }
    }
}