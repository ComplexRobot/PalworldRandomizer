import Assert from "node:assert/strict";
import { test } from "node:test";
import { PhysicalSize } from "@tauri-apps/api/dpi";
import { PageView } from "./PageView.ts";

/** The size of the window, and the one that Windows gives it while it is minimized. */
const _sizes: readonly PhysicalSize[] = [new PhysicalSize(1000, 700), new PhysicalSize(160, 28)];

/** The numbers of calls after which the window changes, up to more than the view makes for one that keeps its size. */
const _moments: readonly number[] = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];

/** The scales of the display at which GTK draws, which are whole numbers. */
const _scales: readonly number[] = [1, 2, 3];

/** The width of the window during the splash in points, each as many pixels wide as the scale. */
const _splashWidth = 640;

/**
 * Puts the page over a window of the first size and attaches it. The window takes the second size after that many calls
 * of the view. Returns the share of the width of the window that the page then keeps, which Tauri calculates from both
 * widths when the page gets a size.
 */
async function ShareAfter(first: PhysicalSize, second: PhysicalSize, calls: number): Promise<number | null> {
    let size = first;
    let done = 0;
    let page = first.width;
    let share: number | null = null;

    /** Counts a call, after which the window may take its second size, and returns the result of the call. */
    function Count<Result>(result: Result): Promise<Result> {
        done += 1;

        if (done === calls) {
            size = second;
        }

        return Promise.resolve(result);
    }

    const view = new PageView({
        setPosition: () => Count(undefined),
        setFocus: () => Count(undefined),

        /** Gives the page the width, and a new share once it follows the window. */
        setSize(given) {
            page = given.width;
            share = share === null ? null : page / size.width;
            return Count(undefined);
        },

        /** Gives the page its share. */
        setAutoResize() {
            share = page / size.width;
            return Count(undefined);
        },
    }, { innerSize: () => Count(size), scaleFactor: () => Count(1), isMinimized: () => Count(false) });
    await view.Cover();
    await view.Attach();
    return share;
}

/** The left end of the page during the splash at the scale of the display, in points, to which GTK rounds it. */
async function LeftBesideSplash(scale: number): Promise<number> {
    let left = 0;
    const view = new PageView({
        setSize: () => Promise.resolve(),
        setAutoResize: () => Promise.resolve(),
        setFocus: () => Promise.resolve(),

        /** Puts the page at the nearest point. */
        setPosition(place) {
            left = Math.round(place.x / scale);
            return Promise.resolve();
        },
    }, {
        innerSize: () => Promise.resolve(new PhysicalSize(_splashWidth * scale, _splashWidth * scale)),
        scaleFactor: () => Promise.resolve(scale),
        isMinimized: () => Promise.resolve(false),
    });
    await view.StepAside();
    return left;
}

await test("the page fills the window after a minimize or a restore at any moment of the start", async () => {
    const orders = [_sizes, _sizes.toReversed()];
    const shares = await Promise.all(orders.flatMap(([first, second]) => {
        Assert.ok(first !== undefined && second !== undefined);
        return _moments.map(calls => ShareAfter(first, second, calls));
    }));
    Assert.deepEqual(shares, shares.map(() => 1));
});

await test("one point of the page stays in the window during the splash at each scale of the display", async () => {
    const lefts = await Promise.all(_scales.map(LeftBesideSplash));
    Assert.deepEqual(lefts, _scales.map(() => _splashWidth - 1));
});