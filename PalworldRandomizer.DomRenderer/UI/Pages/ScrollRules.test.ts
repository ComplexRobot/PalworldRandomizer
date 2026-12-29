import Assert from "node:assert/strict";
import { test } from "node:test";
import type { IPoint } from "../Shared/IPoint.ts";
import type { IScrolledSize } from "./IScrolledSize.ts";
import { FittedPlace, PlaceAt } from "./ScrollRules.ts";

/** The size of an element at first, which can scroll down by 60 pixels. */
const _first: IScrolledSize = { Width: 100, Height: 40, ContentWidth: 100, ContentHeight: 100 };

/** The same element in a larger size, in which it can scroll down by 30 pixels. */
const _large: IScrolledSize = { ..._first, Height: 70 };

/** The end of the content at the first size. */
const _end: IPoint = { Left: 0, Top: 60 };

/** The end of the content at the larger size. */
const _largeEnd: IPoint = { Left: 0, Top: 30 };

await test("an element too large for the wanted position goes there again at its former size", () => {
    const limited = FittedPlace(PlaceAt(_end, _first), _large, _largeEnd);
    Assert.deepEqual([limited.Shown, limited.IsLimited], [_end, true]);
    const back = FittedPlace({ ...limited, Shown: _largeEnd }, _first, _largeEnd);
    Assert.deepEqual(back, PlaceAt(_end, _first));
});

await test("an element that can show the wanted position at another size stays where the browser put it", () => {
    const wrapped: IScrolledSize = { ..._first, Width: 50, ContentWidth: 50, ContentHeight: 200 };
    const now: IPoint = { Left: 0, Top: 120 };
    const place = FittedPlace(PlaceAt(_end, _first), wrapped, now);
    Assert.deepEqual([place.Wanted, place.Shown, place.IsLimited], [_end, now, false]);
});

await test("a position counts as that of the user unless the browser limits it or told it before", () => {
    const scrolled: IPoint = { Left: 0, Top: 28 };
    const place = PlaceAt(_end, _first);
    Assert.deepEqual(PlaceAt(_largeEnd, _large, place), { ...place, Shown: _largeEnd });
    Assert.deepEqual(PlaceAt({ Left: 0, Top: 29 }, _large, place).Wanted, _end);
    Assert.deepEqual(PlaceAt(scrolled, _large, place).Wanted, scrolled);
    Assert.deepEqual(PlaceAt(_largeEnd, _first, place).Wanted, _largeEnd);
    Assert.deepEqual(PlaceAt(_largeEnd, _first, { ...place, Shown: _largeEnd }).Wanted, _end);
});

await test("a hidden element, which has no size, keeps its place whatever the browser tells of it", () => {
    const place = PlaceAt(_end, _first);
    const hidden: IScrolledSize = { Width: 0, Height: 0, ContentWidth: 0, ContentHeight: 0 };
    Assert.deepEqual(PlaceAt({ Left: 0, Top: 0 }, hidden, place), place);
});