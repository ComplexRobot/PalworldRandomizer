import { IsByPointer } from "../../Renderer/PointerClicks.ts";
import { IsLeftPress, LeftButton } from "./MouseButtons.ts";

/**
 * The handlers of a button that acts once on the press of the left mouse button, and not on its release. The keyboard
 * clicks the button without a press. Assistive technology does so too, or it first dispatches a press that counts no
 * clicks. In Chromium the click that follows such a press counts one, as that of the mouse does.
 */
export class PressHandlers {
    /** Whether the last press on the button was one of the left mouse button, whose click then does nothing more. */
    private _tookPress = false;

    /**
     * Acts on a press of the left mouse button, but not on the right click that a Mac makes with it, and tells act that
     * a pointer pressed.
     */
    public OnMouseDown(event: MouseEvent, act: (isByPointer: boolean) => void): void {
        this._tookPress = event.button === LeftButton && IsByPointer(event);

        if (this._tookPress && IsLeftPress(event)) {
            act(true);
        }
    }

    /** Acts on a click, except on the one that ends a press of the left mouse button. Tells act whose click it is. */
    public OnClick(event: MouseEvent, act: (isByPointer: boolean) => void): void {
        const isByPointer = IsByPointer(event);

        if (!this._tookPress || !isByPointer) {
            act(isByPointer);
        }
    }
}