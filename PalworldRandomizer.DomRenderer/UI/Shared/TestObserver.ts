/** What an observer reports of an element. */
type ObservedSize = Pick<ResizeObserverEntry, "target" | "contentRect">;

/** A function that takes the elements whose size an observer reports. */
type SizeReport = (entries: readonly ObservedSize[]) => void;

/**
 * Gives the page a ResizeObserver that reports no size by itself, since jsdom lays nothing out, and returns the
 * function that has each observer report the size for the elements that it observes.
 */
export function AddObserver(): (contentRect: DOMRectReadOnly) => void {
    const observers = new Map<SizeReport, ReadonlySet<Element>>();

    /** An observer that reports each size of the test. */
    function TestObserver(report: SizeReport): Pick<ResizeObserver, "observe" | "unobserve" | "disconnect"> {
        const targets = new Set<Element>();
        return {
            /** Reports the sizes for the element from now on. */
            observe(target) {
                targets.add(target);
                observers.set(report, targets);
            },

            /** Reports no more sizes for the element. */
            unobserve(target) {
                targets.delete(target);
            },

            /** Reports no more sizes. */
            disconnect() {
                observers.delete(report);
            },
        };
    }

    Object.defineProperty(globalThis, "ResizeObserver", { value: TestObserver, configurable: true });
    return contentRect => {
        observers.forEach((targets, report) => {
            report(Array.from(targets, (target): ObservedSize => ({ target, contentRect })));
        });
    };
}