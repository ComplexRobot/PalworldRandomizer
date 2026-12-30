/** How the controls of Setup lie that a first visit needs. */
interface ISetupLayout {
    /** The number of the controls: the language, and the text box, the warning and the buttons of each file. */
    readonly Count: number;

    /** Those that a toast covers, be it only at an edge, each with its place and that of the toast. */
    readonly Covered: readonly string[];

    /** The names of those that lie before the control that the Tab key reaches before them. */
    readonly Misplaced: readonly string[];
}

/** Reads the layout. Runs in the page. */
export function SetupLayout(): ISetupLayout {
    const toasts = [...document.querySelectorAll(".toast")].map(toast => toast.getBoundingClientRect());
    const language = [...document.querySelectorAll<HTMLElement>(".setup select")].slice(0, 1);
    const files = document.querySelectorAll<HTMLElement>(".file-box :is(textarea, button)");
    const controls = [...language, ...files].map(control => {
        const label = control instanceof HTMLTextAreaElement || control instanceof HTMLSelectElement
            ? control.labels[0] : undefined;
        return { Name: control.ariaLabel ?? (label ?? control).textContent, Area: control.getBoundingClientRect() };
    })
        .filter(({ Area: area }) => area.width > 0 && area.height > 0);
    return {
        Count: controls.length,
        Covered: controls.flatMap(({ Name: name, Area: area }) => toasts.filter(toast => area.left < toast.right
            && toast.left < area.right && area.top < toast.bottom && toast.top < area.bottom)
            .map(toast => `${name}: ${JSON.stringify(area)} under ${JSON.stringify(toast)}`)),
        Misplaced: controls.filter(({ Area: area }, place) => {
            const before = controls[place - 1]?.Area;
            return before !== undefined && area.top < before.bottom
                && (area.left < before.right || area.bottom <= before.top);
        }).map(({ Name: name }) => name),
    };
}