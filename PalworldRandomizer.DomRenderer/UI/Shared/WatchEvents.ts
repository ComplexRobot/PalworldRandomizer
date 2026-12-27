/** Hands each event of the browser with the name at the element to the handler, until the returned call. */
export function WatchEvents<Name extends keyof HTMLElementEventMap>(target: HTMLElement, name: Name,
    take: (event: HTMLElementEventMap[Name]) => void): () => void;

/** Hands each event with the name at the target to the handler, as one that the app itself sends. */
export function WatchEvents(target: EventTarget, name: string, take: (event: Event) => void): () => void;

/** Hands each event with the name at the target to the handler, until the returned call. */
export function WatchEvents(target: EventTarget, name: string, take: (event: Event) => void): () => void {
    target.addEventListener(name, take);
    return () => {
        target.removeEventListener(name, take);
    };
}