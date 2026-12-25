/** Leaves the keyboard focus where it is on the press of a mouse button, which moves it otherwise. */
export function KeepFocus(press: Pick<MouseEvent, "preventDefault">): void {
    press.preventDefault();
}