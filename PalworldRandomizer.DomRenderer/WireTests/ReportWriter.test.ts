import Assert from "node:assert/strict";
import { test } from "node:test";
import { InvalidMessageError } from "../Wire/InvalidMessageError.ts";
import { type Report, ReportWriter } from "../Wire/ReportWriter.ts";

/** A click on node 3. */
const _click = { Kind: "Clicked", Node: 3 } as const satisfies Report;

await test("reports are numbered from 1 up in the order of writing and carry the fields of their kind", () => {
    const writer = new ReportWriter();
    const moved: Report = { Kind: "StripMoved", Node: 7, Left: 1.5, Top: 2, LeftButtonDown: true };
    const written = [writer.Write(_click), writer.Write(moved)];
    const messages = written.map((message): unknown => JSON.parse(message));
    Assert.deepEqual(messages, [
        { Kind: "Report", Version: 1, Sequence: 1, Report: { Kind: "Clicked", Node: 3 } },
        { Kind: "Report", Version: 1, Sequence: 2, Report: moved },
    ]);
});

await test("a report that fails a check of presentation is not written and takes no number", () => {
    const writer = new ReportWriter();
    const withExtraField = { Kind: "Clicked", Node: 3, Html: "<b>" } as const;
    Assert.throws(() => writer.Write({ Kind: "StripMoved", Node: 7, Left: Number.NaN, Top: 2, LeftButtonDown: false }),
        InvalidMessageError);
    Assert.throws(() => writer.Write({ Kind: "Clicked", Node: 0 }), InvalidMessageError);
    Assert.throws(() => writer.Write(withExtraField), InvalidMessageError);
    const message: unknown = JSON.parse(writer.Write(_click));
    Assert.deepEqual(message, { Kind: "Report", Version: 1, Sequence: 1, Report: { Kind: "Clicked", Node: 3 } });
});

await test("each input is written with whether its default action was canceled", () => {
    const writer = new ReportWriter();
    const inputs: readonly Report[] = [
        { Kind: "KeyPressed", Key: "LetterT", Modifiers: ["Control"], DefaultCanceled: true },
        { Kind: "TextInput", DefaultCanceled: false },
        { Kind: "PointerButtonPressed", PointerButton: "Back", DefaultCanceled: true },
    ];
    const messages = inputs.map((input): unknown => JSON.parse(writer.Write(input)));
    Assert.deepEqual(messages,
        inputs.map((input, index) => ({ Kind: "Report", Version: 1, Sequence: index + 1, Report: input })));
});

await test("a key press that names a modifier key twice is not written", () => {
    const writer = new ReportWriter();
    const press: Report = { Kind: "KeyPressed", Key: "Tab", Modifiers: ["Shift", "Shift"], DefaultCanceled: false };
    Assert.throws(() => writer.Write(press), InvalidMessageError);
});