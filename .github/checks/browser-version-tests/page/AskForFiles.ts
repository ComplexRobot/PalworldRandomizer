/**
 * Makes the browser give the page a remembered file only after a question to the user, who allows it, as Chrome does on
 * a later visit. The page may ask for as many files as it wants during a click, and for none once the user has answered
 * the first question, because the click is over then. This starts with the first document after the key
 * PageNames.AskingKey came into the storage.
 */
export function AskForFiles(): void {
    if (localStorage.getItem(window.PageNames.AskingKey) === null) {
        return;
    }

    const allowed = new Set<string>();
    let isClickOver = true;
    window.AskedFiles = [];
    addEventListener("click", () => {
        isClickOver = false;
    }, true);

    /** Has the method of the handles do what act does with the name of the file. */
    function Replace(method: "queryPermission" | "requestPermission",
        act: (name: string) => Promise<PermissionState>): void {
        Object.defineProperty(FileSystemFileHandle.prototype, method, {
            /** Answers for the file. */
            value(this: FileSystemFileHandle) {
                return act(this.name);
            },
        });
    }

    Replace("queryPermission", name => Promise.resolve(allowed.has(name) ? "granted" : "prompt"));
    Replace("requestPermission", async name => {
        if (isClickOver) {
            throw new DOMException("User activation is required to request permissions.", "SecurityError");
        }

        window.AskedFiles.push(name);
        await new Promise(resolve => setTimeout(resolve));
        isClickOver = true;
        allowed.add(name);
        return "granted";
    });
}