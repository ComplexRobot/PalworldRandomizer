import Assert from "node:assert/strict";
import { test } from "node:test";
import { CancelsDefault } from "../Wire/InputQueries.ts";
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

await test("a query reaches presentation in the call, and the decision it returns gives the answer", () => {
    const asked: string[] = [];
    const answer = CancelsDefault({ Kind: "KeyPressed", Key: "LetterT", Modifiers: ["Control"] }, message => {
        asked.push(message);
        return JSON.stringify({ Kind: "Decision", Version: 1, CancelsDefault: true });
    });
    Assert.equal(answer, true);
    const queries: unknown[] = asked.map((message): unknown => JSON.parse(message));
    Assert.deepEqual(queries, [{
        Kind: "Query", Version: 1, Query: { Kind: "KeyPressed", Key: "LetterT", Modifiers: ["Control"] },
    }]);
});

await test("a query that fails a check is not sent, and a malformed decision is rejected", () => {
    const asked: string[] = [];
    const decide = (decision: string) => (message: string) => {
        asked.push(message);
        return decision;
    };
    const textInput = { Kind: "TextInput" } as const;
    Assert.throws(() => CancelsDefault({ Kind: "KeyPressed", Key: "Tab", Modifiers: ["Shift", "Shift"] }, decide("")),
        InvalidMessageError);
    Assert.deepEqual(asked, []);
    Assert.throws(() => CancelsDefault(textInput, decide("yes")), InvalidMessageError);
    Assert.throws(() => CancelsDefault(textInput, decide(JSON.stringify({ Kind: "Decision", Version: 1 }))),
        InvalidMessageError);
    Assert.throws(() => CancelsDefault(textInput,
        decide(JSON.stringify({ Kind: "Decision", Version: 2, CancelsDefault: true }))), InvalidMessageError);
    Assert.throws(() => CancelsDefault(textInput,
        decide(JSON.stringify({ Kind: "Decision", Version: 1, CancelsDefault: "true" }))), InvalidMessageError);
});