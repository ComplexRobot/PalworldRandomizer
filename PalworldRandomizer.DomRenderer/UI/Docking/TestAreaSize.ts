/** A function that takes the observed sizes. */
type SizeReport = (entries: readonly Pick<ResizeObserverEntry, "contentRect">[]) => void;

/** The pixels of a rem in the pages of these tests. */
const _rem = 16;

/**
 * Gives the page a ResizeObserver that reports no size by itself, since jsdom lays nothing out, and returns the
 * function that reports the width and the height in rem to each observer.
 */
export function AddAreaSizes(): (width: number, height: number) => void {
    const reports = new Set<SizeReport>();

    /** An observer that reports each size of the test. */
    function SizedObserver(report: SizeReport): Pick<ResizeObserver, "observe" | "disconnect"> {
        return {
            /** Reports the sizes from now on. */
            observe() {
                reports.add(report);
            },

            /** Reports no more sizes. */
            disconnect() {
                reports.delete(report);
            },
        };
    }

    Object.defineProperty(globalThis, "ResizeObserver", { value: SizedObserver, configurable: true });
    document.documentElement.style.fontSize = `${String(_rem)}px`;
    return (width, height) => {
        const contentRect = new DOMRect(0, 0, width * _rem, height * _rem);
        reports.forEach(report => {
            report([{ contentRect }]);
        });
    };
}