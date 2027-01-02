/** The least font size of a text box into which an iPhone does not zoom, in pixels. */
const _leastFontSize = 16;

/** Whether an iPhone leaves the zoom of the page as it is when the user taps into the box. */
export function PreventsZoom(box: Element): boolean {
    return Number.parseFloat(getComputedStyle(box).fontSize) >= _leastFontSize;
}