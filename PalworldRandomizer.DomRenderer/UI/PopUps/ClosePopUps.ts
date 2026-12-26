/** Closes each open list and menu of the page, which gives the focus back to what had it before. */
export function ClosePopUps(): void {
    document.querySelectorAll<HTMLElement>("[popover]").forEach(popUp => {
        popUp.hidePopover();
    });
}