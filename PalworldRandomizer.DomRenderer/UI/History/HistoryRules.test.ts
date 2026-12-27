import Assert from "node:assert/strict";
import { test } from "node:test";
import { CanGoBack, CanGoForward, GoBack, GoForward, GoTo, NewHistory, Visit } from "./HistoryRules.ts";
import type { IHistory } from "./IHistory.ts";
import type { IHistoryEntry } from "./IHistoryEntry.ts";

/** The first entry of a history. */
const _first: IHistoryEntry = { Text: null };

/** The second entry of a history. */
const _second: IHistoryEntry = { Text: "Same text" };

/** The third entry of a history, with the text of the second one. */
const _third: IHistoryEntry = { Text: "Same text" };

/** A history of three entries, of which the last one is current. */
function ThreeEntries(): IHistory {
    return Visit(Visit(NewHistory(_first), _second), _third);
}

/** Whether the user can go back and whether forward. */
function WaysOf(history: IHistory): readonly [boolean, boolean] {
    return [CanGoBack(history), CanGoForward(history)];
}

await test("a page that opens has one current entry and no way back or forward", () => {
    const history = NewHistory(_first);
    Assert.deepEqual(history, { Behind: [], Current: _first, Ahead: [] });
    Assert.deepEqual(WaysOf(history), [false, false]);
});

await test("a visited entry is current and has the entry before it behind", () => {
    const first = NewHistory(_first);
    const history = Visit(first, _second);
    Assert.equal(history.Current, _second);
    Assert.deepEqual(history.Behind, [first.Current]);
    Assert.deepEqual(WaysOf(history), [true, false]);
});

await test("back and forward move one entry, with the entries both ways nearest first", () => {
    const last = ThreeEntries();
    const [, first] = last.Behind;
    Assert.ok(first);
    Assert.equal(last.Behind[0], _second);
    const middle = GoBack(last);
    Assert.equal(middle.Current, _second);
    Assert.deepEqual(WaysOf(middle), [true, true]);
    const start = GoBack(middle);
    Assert.equal(start.Current, first);
    Assert.equal(start.Ahead[0], _second);
    Assert.equal(start.Ahead[1], _third);
    Assert.deepEqual(WaysOf(start), [false, true]);
    Assert.equal(GoForward(start).Current, _second);
    Assert.deepEqual(GoForward(GoForward(start)), last);
});

await test("back at the first entry and forward at the last one change nothing", () => {
    const last = ThreeEntries();
    const first = GoBack(GoBack(last));
    Assert.equal(GoForward(last), last);
    Assert.equal(GoBack(first), first);
});

await test("a chosen entry behind or ahead is current at once", () => {
    const last = ThreeEntries();
    const [, first] = last.Behind;
    const start = GoTo(last, first);
    Assert.equal(start.Current, first);
    Assert.equal(GoTo(start, _third).Current, _third);
});

await test("a visit after going back drops the entries that were ahead", () => {
    const fourth: IHistoryEntry = { Text: "Fourth" };
    const history = Visit(GoBack(ThreeEntries()), fourth);
    Assert.equal(history.Current, fourth);
    Assert.equal(history.Behind[0], _second);
    Assert.deepEqual(history.Ahead, []);
    Assert.deepEqual(WaysOf(history), [true, false]);
});

await test("an entry that the history dropped cannot be gone to", () => {
    const history = Visit(GoBack(ThreeEntries()), { Text: "Fourth" });
    Assert.equal(GoTo(history, _third), history);
});