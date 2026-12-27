/** The selector of an element that can take the focus although it is no control, as a page can. */
const _focusable = "[tabindex]";

/** The way of the focus from a section that goes to the one that comes in its place, or else to the page around it. */
export class SectionFocus {
    /** The element that had the focus in the section that went off the screen last, or null when none there had it. */
    private _lost: Element | null = null;

    /** The page around the section that had the focus last, or null while none had it. */
    private _page: HTMLElement | null = null;

    /**
     * Gives the focus that went with the last section to this one, which came on the screen. The returned call notes
     * the focus in this one when it goes or its page is hidden.
     */
    public Enter(section: HTMLElement): () => void {
        this.MoveTo(section);
        return () => {
            const focused = document.activeElement;

            if (section.contains(focused)) {
                this._lost = focused;
                this._page = section.parentElement?.closest<HTMLElement>(_focusable) ?? null;
            }
        };
    }

    /** Gives the focus that went with the last section to the page when no section took it. */
    public Leave(): void {
        this.MoveTo(this._page);
    }

    /** Moves the lost focus to the element. An element that is still in the document was only hidden and keeps it. */
    private MoveTo(target: HTMLElement | null): void {
        if (this._lost?.isConnected === false) {
            target?.focus({ preventScroll: true });
        }

        this._lost = null;
    }
}