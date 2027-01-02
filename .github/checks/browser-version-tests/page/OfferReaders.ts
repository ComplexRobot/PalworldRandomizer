/** Gives the other changes of the page and the tests what reads the status of the game files and a toast. */
export function OfferReaders(): void {
    window.FilesStatus = () => document.querySelector(".files-status [role=status]")?.textContent;
    window.ToastOf = toast => [toast.querySelector(".toast-title")?.textContent ?? "",
        toast.querySelector(".toast-text")?.textContent ?? ""];
}