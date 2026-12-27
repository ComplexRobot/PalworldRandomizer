/**
 * Gives the pop-up the distances from the left, the top and the right edge of the window to the left, the bottom and
 * the right edge of the button before it, from which its style sheet places it.
 */
export function MeasureButton(popUp: HTMLElement): void {
    const button = popUp.previousElementSibling?.getBoundingClientRect();

    if (button !== undefined) {
        popUp.style.setProperty("--button-left", `${String(button.left)}px`);
        popUp.style.setProperty("--button-bottom", `${String(button.bottom)}px`);
        popUp.style.setProperty("--button-right", `${String(window.innerWidth - button.right)}px`);
    }
}