/** The least contrast of a text with what lies behind it, by the guidelines for accessible web pages. */
const _textContrast = 4.5;

/** The least contrast of a line or a symbol with what lies beside it, by the same guidelines. */
export const LineContrast = 3;

/** The parts of a color from 0 to 255: red, green, blue and how much it covers. */
type Parts = readonly [number, number, number, number];

/** The parts of a color in the form that a style gives. */
function PartsOf(color: string): Parts {
    const canvas = new OffscreenCanvas(1, 1).getContext("2d");

    if (canvas === null) {
        throw new Error("The engine draws no color.");
    }

    canvas.fillStyle = color;
    canvas.fillRect(0, 0, 1, 1);
    const [red = 0, green = 0, blue = 0, cover = 0] = canvas.getImageData(0, 0, 1, 1).data;
    return [red, green, blue, cover];
}

/** How bright the color is, from 0 to 1. */
function Brightness(color: string): number {
    const [red, green, blue] = PartsOf(color).map(part => {
        const share = part / 255;
        return share <= 0.04045 ? share / 12.92 : ((share + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * (red ?? 0) + 0.7152 * (green ?? 0) + 0.0722 * (blue ?? 0);
}

/** The contrast of two colors, from 1 to 21. */
export function Contrast(first: string, second: string): number {
    const [dark = 0, light = 0] = [Brightness(first), Brightness(second)].sort((one, other) => one - other);
    return (light + 0.05) / (dark + 0.05);
}

/** The color behind the content of the element: its background, or that of the closest element that has one. */
export function Background(element: Element): string {
    for (let place: Element | null = element; place !== null; place = place.parentElement) {
        const { backgroundColor: color } = getComputedStyle(place);

        if (PartsOf(color)[3] > 0) {
            return color;
        }
    }

    return "Canvas";
}

/** Whether the text of the element stands out from what lies behind it. */
export function IsReadable(element: Element): boolean {
    return Contrast(getComputedStyle(element).color, Background(element)) >= _textContrast;
}

/** How much of the element shows, by its own opacity and that of all around it, from 0 to 1. */
export function Opacity(element: Element): number {
    const own = Number(getComputedStyle(element).opacity);
    return element.parentElement === null ? own : own * Opacity(element.parentElement);
}