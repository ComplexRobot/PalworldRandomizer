import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Area } from "../Shared/Area.ts";
import type { DropSpot } from "./DropSpot.ts";
import { DropSpotAt, IsOverStrip, ReorderArea } from "./DropSpots.ts";

/** The least window of the desktop app. */
const _leastWindow: Area = { left: 0, top: 0, right: 480, bottom: 360 };

/** The strip of that window with one row of tabs. */
const _strip: Area = { left: 0, top: 0, right: 480, bottom: 46 };

/** A strip that leaves the pages 84 pixels of that window. */
const _highStrip: Area = { ..._strip, bottom: 276 };

/** A strip of which that window shows the last 44 pixels, once it has scrolled to the pages. */
const _scrolledStrip: Area = { ..._strip, top: -232, bottom: 44 };

/** A strip that lies above the window, which has scrolled past it. */
const _goneStrip: Area = { ..._strip, top: -60, bottom: -14 };

/** Where a tab goes that is dropped at the point in the least window with the strip. */
function SpotAt(left: number, top: number, strip = _strip): DropSpot | null {
    return DropSpotAt({ Left: left, Top: top }, strip, _leastWindow);
}

/** Whether a pointer at the distance from the top counts as over the strip of the least window. */
function IsOver(top: number, wasOver: boolean, strip = _strip): boolean {
    return IsOverStrip({ Left: 240, Top: top }, strip, _leastWindow, wasOver);
}

await test("each edge takes a band below the strip, and the middle takes the rest", () => {
    Assert.deepEqual([SpotAt(0, 200), SpotAt(95, 200), SpotAt(96, 200)], ["Left", "Left", "Middle"]);
    Assert.deepEqual([SpotAt(479, 200), SpotAt(385, 200), SpotAt(384, 200)], ["Right", "Right", "Middle"]);
    Assert.deepEqual([SpotAt(240, 46), SpotAt(240, 141), SpotAt(240, 142)], ["Top", "Top", "Middle"]);
    Assert.deepEqual([SpotAt(240, 359), SpotAt(240, 265), SpotAt(240, 264)], ["Bottom", "Bottom", "Middle"]);
});

await test("a point outside the window is no place for a tab", () => {
    Assert.deepEqual([SpotAt(-1, 200), SpotAt(480, 200), SpotAt(240, 360), SpotAt(240, 45)], [null, null, null, null]);
});

await test("in a corner the edge counts whose band the point lies deeper in", () => {
    Assert.deepEqual([SpotAt(12, 350), SpotAt(5, 350)], ["Bottom", "Left"]);
    Assert.deepEqual([SpotAt(470, 60), SpotAt(460, 60)], ["Right", "Top"]);
});

await test("every place stays in reach under a strip that fills most of the window or has scrolled away", () => {
    const strips = [_highStrip, _scrolledStrip, _goneStrip];
    const found = strips.map(strip => {
        const top = Math.max(strip.bottom, 0);
        const halfway = (top + _leastWindow.bottom) / 2;
        return [SpotAt(1, halfway, strip), SpotAt(478, halfway, strip), SpotAt(240, top + 10, strip),
            SpotAt(240, 355, strip), SpotAt(240, halfway, strip)];
    });
    Assert.deepEqual(found, strips.map(() => ["Left", "Right", "Top", "Bottom", "Middle"]));
});

await test("a pointer leaves the strip a little below it, and comes back only over the strip itself", () => {
    Assert.deepEqual([IsOver(45, false), IsOver(46, false)], [true, false]);
    Assert.deepEqual([IsOver(69, true), IsOver(70, true)], [true, false]);
    Assert.deepEqual([IsOver(282, true, _highStrip), IsOver(283, true, _highStrip)], [true, false]);
    Assert.deepEqual([IsOver(-20, false), IsOver(-20, true)], [true, true]);
});

await test("a band at the bottom of a window full of tabs stands for the pages, unless the press was in it", () => {
    const full: Area = { ..._strip, bottom: 900 };
    const [above, inBand] = [335, 336].map(top => ReorderArea(full, _leastWindow, { Left: 240, Top: top }));
    Assert.deepEqual([above?.bottom, inBand?.bottom], [336, 900]);
    Assert.deepEqual([_strip, _highStrip].map(strip => ReorderArea(strip, _leastWindow, { Left: 240, Top: 20 })),
        [_strip, _highStrip]);
    Assert.equal(SpotAt(240, 358, above), "Bottom");
});