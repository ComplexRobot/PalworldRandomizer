import Assert from "node:assert/strict";
import { mock, test } from "node:test";
import type { DragEnding } from "./DragEnding.ts";
import type { INumberRange } from "./INumberRange.ts";
import type { IPoint } from "./IPoint.ts";
import { NumberDrag } from "./NumberDrag.ts";

/** A small range. */
const _small: INumberRange = { Least: 1, Greatest: 100 };

/** A large range. */
const _large: INumberRange = { Least: 0, Greatest: 999 };

/** The range of the random seed. */
const _seed: INumberRange = { Least: 0, Greatest: 999999999 };

/** Where the pointer goes down. */
const _press: IPoint = { Left: 500, Top: 300 };

/** How far the pointer goes before the number changes. */
const _reach = 8;

/** How far the pointer goes for each step. */
const _stepWidth = 4;

/** What a drag from 20 in the small range starts from. */
const _start = { Number: 20, Range: _small } as const;

/** The number that shows once the pointer has gone from the press on the start by the distance, across and down. */
function NumberAt(start: number, distance: number, range: INumberRange, down = 0): number | null {
    const onDrag = mock.fn((number: number | null) => number);
    NumberDrag(_press, () => ({ Number: start, Range: range }), onDrag, mock.fn())
        .Move({ Left: _press.Left + distance, Top: _press.Top + down });
    return onDrag.mock.calls[0]?.arguments[0] ?? null;
}

/** The number that shows after the count of steps, which is negative for steps to the left. */
function NumberAfter(start: number, steps: number, range: INumberRange): number | null {
    return NumberAt(start, Math.sign(steps) * _reach + steps * _stepWidth, range);
}

/** The numbers that a drag reports which moves from 20 by the distances and then ends. */
function Reports(distances: readonly number[], ending: DragEnding): readonly number[] {
    const onChange = mock.fn((number: number) => number);
    const drag = NumberDrag(_press, () => _start, mock.fn(), onChange);
    distances.forEach(distance => {
        drag.Move({ Left: _press.Left + distance, Top: _press.Top });
    });
    Assert.equal(onChange.mock.callCount(), 0);
    drag.End(ending);
    return onChange.mock.calls.map(call => call.arguments[0]);
}

await test("a pointer that goes past the reach changes the number by one, and to the left lowers it", () => {
    Assert.equal(NumberDrag(_press, () => _start, mock.fn(), mock.fn()).Reach, _reach);
    Assert.deepEqual([-13, -12, -9, -8, 0, 8, 9, 12, 13].map(distance => NumberAt(20, distance, _small)),
        [18, 19, 19, 20, 20, 20, 21, 21, 22]);
});

await test("a pointer that goes up or down changes no number", () => {
    Assert.equal(NumberAt(20, 0, _small, 200), 20);
    Assert.equal(NumberAt(20, 0, _small, -200), 20);
});

await test("a drag reaches every number of a small range, in both directions", () => {
    const steps = Array.from(new Array<null>(99).keys(), index => index + 1);
    Assert.deepEqual(steps.map(step => NumberAfter(1, step, _small)), steps.map(step => 1 + step));
    Assert.deepEqual(steps.map(step => NumberAfter(100, -step, _small)), steps.map(step => 100 - step));
    Assert.equal(NumberAfter(1, 300, _small), 100);
    Assert.equal(NumberAfter(100, -300, _small), 1);
});

await test("the steps through a large range grow and lead to round numbers", () => {
    Assert.deepEqual([1, 10, 11, 12, 20, 21, 22, 27, 28, 90].map(step => NumberAfter(105, step, _large)),
        [106, 115, 120, 130, 210, 300, 400, 900, 999, 999]);
    Assert.deepEqual([1, 10, 11, 20, 21, 23, 24, 90].map(step => NumberAfter(500, -step, _large)),
        [499, 490, 480, 390, 300, 100, 0, 0]);
});

await test("one drag gets from one end of the largest range to the other", () => {
    Assert.equal(NumberAfter(0, 100, _seed), _seed.Greatest);
    Assert.equal(NumberAfter(_seed.Greatest, -100, _seed), 0);
    Assert.equal(NumberAt(123456789, 1000000, _seed), _seed.Greatest);
});

await test("a drag keeps the decimals of a number clean", () => {
    const range: INumberRange = { Least: 0, Greatest: 99999, IsDecimal: true };
    Assert.equal(NumberAfter(8.2, -1, range), 7.2);
    Assert.equal(NumberAfter(0.5, 1, range), 1.5);
    Assert.equal(NumberAfter(0.5, -1, range), 0);
});

await test("a release and a lost pointer report the last number, once", () => {
    Assert.deepEqual(Reports([20, 40, 16], "Released"), [22]);
    Assert.deepEqual(Reports([20, 40, 16], "Lost"), [22]);
});

await test("Escape, a canceled pointer and a drag back to the start report nothing", () => {
    Assert.deepEqual(Reports([20], "Escaped"), []);
    Assert.deepEqual(Reports([20], "Canceled"), []);
    Assert.deepEqual(Reports([20, 0], "Released"), []);
});

await test("a drag asks once what it starts from, at its first move and not at the press", () => {
    const begin = mock.fn(() => _start);
    const drag = NumberDrag(_press, begin, mock.fn(), mock.fn());
    Assert.equal(begin.mock.callCount(), 0);
    [20, 40].forEach(distance => {
        drag.Move({ Left: _press.Left + distance, Top: _press.Top });
    });
    Assert.equal(begin.mock.callCount(), 1);
});

await test("the end of a drag takes its number from the box", () => {
    const onDrag = mock.fn((number: number | null) => number);
    const drag = NumberDrag(_press, () => _start, onDrag, mock.fn());
    drag.Move({ Left: _press.Left + 20, Top: _press.Top });
    drag.End("Released");
    Assert.deepEqual(onDrag.mock.calls.map(call => call.arguments[0]), [23, null]);
});