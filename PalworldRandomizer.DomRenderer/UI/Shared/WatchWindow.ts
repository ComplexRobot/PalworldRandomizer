/** Hands the events of the names to the handler, before the page gets them, until the returned call. */
export function WatchWindow<Name extends keyof WindowEventMap>(names: readonly Name[],
    take: (event: WindowEventMap[Name]) => void): () => void {
    const watch = new window.AbortController();
    names.forEach(name => {
        window.addEventListener(name, take, { capture: true, signal: watch.signal });
    });
    return () => {
        watch.abort();
    };
}