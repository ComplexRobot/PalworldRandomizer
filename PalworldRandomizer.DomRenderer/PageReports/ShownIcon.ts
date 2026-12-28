/** What shows in the place of an icon: the size of its picture in pixels, such as 8x8, or the text without one. */
export function ShownIcon(place: Element): string {
    const picture = place.querySelector("img");
    return picture === null || picture.naturalWidth === 0 ? place.textContent
        : `${String(picture.naturalWidth)}x${String(picture.naturalHeight)}`;
}