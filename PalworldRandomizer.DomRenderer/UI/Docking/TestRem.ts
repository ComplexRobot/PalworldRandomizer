/** The pixels of a rem in the pages of the tests, unless a test asks for others. */
export const TestRem = 16;

/** Gives the page a rem of the pixels, which jsdom does not know by itself. */
export function SetRem(pixels = TestRem): void {
    document.documentElement.style.fontSize = `${String(pixels)}px`;
}