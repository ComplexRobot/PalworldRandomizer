/**
 * Hands the events of the names to the handler, before the page gets them, until the returned call. The handler can
 * cancel each of them, also a turn of the wheel, for which a browser asks the window to say so.
 */
export function WatchWindow<Name extends keyof WindowEventMap>(names: readonly Name[],
    take: (event: WindowEventMap[Name]) => void): () => void {
    const watch = new window.AbortController();
    names.forEach(name => {
        window.addEventListener(name, take, { capture: true, passive: false, signal: watch.signal });
    });
    return () => {
        watch.abort();
    };
}