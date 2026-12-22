import Assert from "node:assert/strict";
import { test } from "node:test";
import { InvalidMessageError } from "../Wire/InvalidMessageError.ts";
import { UpdateReader } from "../Wire/UpdateReader.ts";

/** The text of an update message with the sequence and the operations. */
function Update(sequence: number, operations: readonly unknown[]): string {
    return JSON.stringify({ Kind: "Update", Version: 1, Sequence: sequence, Operations: operations });
}

/** The operation that makes the text node 1, which the first update of each test makes. */
const _makeFirstText = { Kind: "MakeText", Node: 1, Role: "Plain" } as const;

/** The operation that sets the text of node 1, which passes only while node 1 is a live text node. */
const _setFirstText = { Kind: "SetText", Node: 1, Text: "after" } as const;

/** The operation that sets an input policy, which names Control+T and the back button. */
const _setInputPolicy = {
    Kind: "SetInputPolicy",
    KeyPresses: [{ Key: "LetterT", Modifiers: ["Control"] }],
    PointerButtons: ["Back"],
    TextDroppingModifiers: ["Control", "Command"],
    TextKeepingModifiers: ["Alt"],
} as const;

/** A reader that took the first update, which made the text node 1. */
function ReaderAfterFirstUpdate(): UpdateReader {
    const reader = new UpdateReader();
    reader.Read(Update(1, [_makeFirstText]));
    return reader;
}

await test("an update that passes every check gives its operations in their order, with markup as plain text", () => {
    const reader = new UpdateReader();
    const update = reader.Read(Update(1, [
        _makeFirstText,
        { Kind: "SetText", Node: 1, Text: "<script>alert(1)</script>" },
        { Kind: "MakeStripEntry", Node: 2, Content: 1 },
    ]));
    Assert.deepEqual(update, {
        Sequence: 1,
        Operations: [
            { Kind: "MakeText", Node: 1, Role: "Plain" },
            { Kind: "SetText", Node: 1, Text: "<script>alert(1)</script>" },
            { Kind: "MakeStripEntry", Node: 2, Content: 1 },
        ],
    });
});

/** Malformed second updates, each by what is wrong with it. */
const _malformedUpdates: Readonly<Record<string, string>> = {
    "not JSON": "{",
    "a list": "[]",
    "another kind of message": JSON.stringify({ Kind: "Report", Version: 1, Sequence: 2, Operations: [] }),
    "another version": JSON.stringify({ Kind: "Update", Version: 2, Sequence: 2, Operations: [] }),
    "an unknown field": JSON.stringify({ Kind: "Update", Version: 1, Sequence: 2, Operations: [], Extra: 1 }),
    "no operations": JSON.stringify({ Kind: "Update", Version: 1, Sequence: 2 }),
    "an unknown operation": Update(2, [{ Kind: "Explode", Node: 1 }]),
    "an operation with an unknown field": Update(2, [{ ..._setFirstText, Html: "<b>" }]),
    "an operation without a field": Update(2, [{ Kind: "SetText", Node: 1 }]),
    "a node as a text": Update(2, [{ ..._setFirstText, Node: "1" }]),
    "a node that is no whole number": Update(2, [{ ..._setFirstText, Node: 1.5 }]),
    "a node of 0": Update(2, [{ ..._setFirstText, Node: 0 }]),
    "a text that is a number": Update(2, [{ ..._setFirstText, Text: 5 }]),
    "an unknown role": Update(2, [{ Kind: "MakeText", Node: 2, Role: "Fancy" }]),
    "a node that is not live": Update(2, [{ ..._setFirstText, Node: 9 }]),
    "a node of another shape": Update(2, [{ Kind: "SetChildren", Node: 1, Children: [] }]),
    "a made node that is not above every other": Update(2, [_makeFirstText]),
    "a node that makes itself its content": Update(2, [{ Kind: "MakeStripEntry", Node: 2, Content: 2 }]),
    "a number that was not finite": Update(2, [
        { Kind: "MakeStrip", Node: 2, Leading: 1, Trailing: 1 },
        { Kind: "SetPlaces", Node: 2, Places: [], Height: null, TrailingLeft: 0 },
    ]),
    "a negative size": Update(2, [
        { Kind: "MakeStrip", Node: 2, Leading: 1, Trailing: 1 },
        { Kind: "SetPlaces", Node: 2, Places: [], Height: -1, TrailingLeft: 0 },
    ]),
    "an input policy without a rule for text": Update(2, [{ ..._setInputPolicy, TextDroppingModifiers: undefined }]),
    "an input policy with an unknown key": Update(2, [
        { ..._setInputPolicy, KeyPresses: [{ Key: "F5", Modifiers: [] }] },
    ]),
    "an input policy with a repeated modifier": Update(2, [
        { ..._setInputPolicy, KeyPresses: [{ Key: "Tab", Modifiers: ["Shift", "Shift"] }] },
    ]),
    "an input policy with a numbered button": Update(2, [{ ..._setInputPolicy, PointerButtons: [3] }]),
    "an input policy of a node": Update(2, [{ ..._setInputPolicy, Node: 1 }]),
    "a valid operation before an invalid one": Update(2, [
        { Kind: "Discard", Nodes: [1] },
        { Kind: "MakeText", Node: 2, Role: "Fancy" },
    ]),
};

await test("a malformed update is rejected and leaves the reader as it was", async context => {
    await Promise.all(Object.entries(_malformedUpdates).map(([fault, message]) => context.test(fault, () => {
        const reader = ReaderAfterFirstUpdate();
        Assert.throws(() => reader.Read(message), InvalidMessageError);
        Assert.deepEqual(reader.Read(Update(2, [_setFirstText])).Operations, [_setFirstText]);
    })));
});

await test("an update that repeats a sequence or skips one is rejected, and the next one in order is read", () => {
    const reader = ReaderAfterFirstUpdate();
    Assert.throws(() => reader.Read(Update(1, [])), { name: "InvalidMessageError", message: /is stale/ });
    Assert.throws(() => reader.Read(Update(3, [])), { name: "InvalidMessageError", message: /skips an update/ });
    Assert.equal(reader.Read(Update(2, [])).Sequence, 2);
});

await test("an input policy is read with its values, and a repeated one is stale", () => {
    const reader = ReaderAfterFirstUpdate();
    const policy = Update(2, [_setInputPolicy]);
    Assert.deepEqual(reader.Read(policy).Operations, [_setInputPolicy]);
    Assert.throws(() => reader.Read(policy), { name: "InvalidMessageError", message: /is stale/ });
});

await test("a discarded node is no longer live, and a node is discarded once", () => {
    const reader = ReaderAfterFirstUpdate();
    reader.Read(Update(2, [{ Kind: "Discard", Nodes: [1] }]));
    Assert.throws(() => reader.Read(Update(3, [_setFirstText])), InvalidMessageError);
    reader.Read(Update(3, [{ Kind: "MakeText", Node: 2, Role: "Plain" }]));
    Assert.throws(() => reader.Read(Update(4, [{ Kind: "Discard", Nodes: [2, 2] }])), InvalidMessageError);
});