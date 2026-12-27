/** Whether the user works on a touch screen, on which the focus in a text box can bring up the on-screen keyboard. */
export function IsTouchScreen(): boolean {
    return window.matchMedia("(pointer: coarse)").matches;
}