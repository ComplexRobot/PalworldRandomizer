/** Notes each text of the status of the game files and each toast, and when the splash closed. */
export function NoteTexts(): void {
    const seen = new WeakSet<Element>();
    window.ToldTexts = { Statuses: [], Toasts: [] };
    new MutationObserver(() => {
        const { ToldTexts: told } = window;
        const status = document.querySelector(".files-status [role=status]")?.textContent;

        if (status !== undefined && status !== told.Statuses.at(-1)) {
            told.Statuses.push(status);
        }

        [...document.querySelectorAll(".toast")].filter(toast => !seen.has(toast)).forEach(toast => {
            seen.add(toast);
            told.Toasts.push([toast.querySelector(".toast-title")?.textContent ?? "",
                toast.querySelector(".toast-text")?.textContent ?? ""]);
        });

        if (document.querySelector(".splash-close") !== null) {
            window.SplashClosed ??= performance.now();
        }
    }).observe(document, {
        subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ["class"],
    });
}