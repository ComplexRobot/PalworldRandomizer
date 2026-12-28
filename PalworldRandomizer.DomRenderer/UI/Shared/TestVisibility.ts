import { mock } from "node:test";

/** What an observer reports of an element. */
type ObservedPart = Pick<IntersectionObserverEntry, "target" | "isIntersecting">;

/** A function that takes the elements that came into view or left it. */
type VisibilityReport = (entries: readonly ObservedPart[]) => void;

/**
 * Gives the page an IntersectionObserver that reports nothing by itself, since jsdom lays nothing out, and returns the
 * function that reports for all observed elements whether they are in view.
 */
export function AddVisibility(): (isVisible: boolean) => void {
    const observers = new Map<Element, VisibilityReport>();

    /** An observer that reports what the test tells. */
    function TestObserver(report: VisibilityReport): Pick<IntersectionObserver, "observe" | "unobserve"> {
        return {
            /** Reports for the element from now on. */
            observe(target) {
                observers.set(target, report);
            },

            /** Reports no more for the element. */
            unobserve: mock.fn((target: Element) => {
                observers.delete(target);
            }),
        };
    }

    Object.defineProperty(globalThis, "IntersectionObserver", { value: TestObserver, configurable: true });
    return isVisible => {
        observers.forEach((report, target) => {
            report([{ target, isIntersecting: isVisible }]);
        });
    };
}