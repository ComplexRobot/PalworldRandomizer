import Assert from "node:assert/strict";
import { readFileSync, writeFileSync } from "node:fs";
import Path from "node:path";
import { test } from "node:test";
import { type Report, ReportKinds, ReportWriter } from "../Wire/ReportWriter.ts";
import { type InputPolicy, type Operation, OperationKinds } from "../Wire/UpdateOperations.ts";
import { UpdateReader } from "../Wire/UpdateReader.ts";
import {
    ContainerDirections, ElementRoles, PointerButtons, PopUpAlignments, ShellKeyModifiers, ShellKeys,
} from "../Wire/WireNames.ts";

/** The environment variable that names the folder of the messages exchanged with the C# tests. */
const _folderVariable = "WIRE_EXCHANGE";

/** The line break between the messages of a file. */
const _lineBreak = "\n";

/** The nodes of the updates that the C# test WireExchangeTests writes, by the names that test gives them. */
const _nodes = {
    TabTitle: 1, TabEntry: 2, PlusEntry: 4, Search: 6, Strip: 7, MenuSymbol: 8, MenuButton: 9, LanguagePopUp: 13,
    MenuLayers: 14, PageHeading: 15, PageColumn: 16, NewTabTitle: 19, NewTabEntry: 20, SettingsHeading: 21,
} as const;

/** An operation that sets the text of a text node or the character of a symbol. */
type TextOperation = Extract<Operation, { readonly Kind: "SetText" | "SetCharacter" }>;

/** The operation that puts the entries of a tab strip at their places. */
type PlacesOperation = Extract<Operation, { readonly Kind: "SetPlaces" }>;

/** The input policy of a shell with one tab on Windows and Linux: Control with T, W, Shift+T, a digit and Tab. */
const _shellPolicy: InputPolicy = {
    Kind: "SetInputPolicy",
    KeyPresses: [
        { Key: "LetterT", Modifiers: ["Control"] },
        { Key: "LetterW", Modifiers: ["Control"] },
        { Key: "LetterT", Modifiers: ["Control", "Shift"] },
        { Key: "Digit1", Modifiers: ["Control"] },
        { Key: "Digit2", Modifiers: ["Control"] },
        { Key: "Digit3", Modifiers: ["Control"] },
        { Key: "Digit4", Modifiers: ["Control"] },
        { Key: "Digit5", Modifiers: ["Control"] },
        { Key: "Digit6", Modifiers: ["Control"] },
        { Key: "Digit7", Modifiers: ["Control"] },
        { Key: "Digit8", Modifiers: ["Control"] },
        { Key: "Digit9", Modifiers: ["Control"] },
        { Key: "Tab", Modifiers: ["Control"] },
        { Key: "Tab", Modifiers: ["Control", "Shift"] },
    ],
    PointerButtons: [],
    TextDroppingModifiers: ["Control", "Command"],
    TextKeepingModifiers: ["Alt"],
};

/** The path of the file in the folder of the exchanged messages, which the environment variable must name. */
function ExchangePath(file: string): string {
    const folder = process.env[_folderVariable] ?? "";

    if (folder === "") {
        throw new Error(`${_folderVariable} names no folder. Run the tests with .github/checks/wire_round_trips.sh.`);
    }

    return Path.join(folder, file);
}

/** The messages of the file of the exchange, one a line, which must hold at least one. */
function ReadMessages(file: string): readonly string[] {
    const messages = readFileSync(ExchangePath(file), "utf8").split(_lineBreak).filter(line => line.length > 0);
    Assert.notEqual(messages.length, 0, `${file} holds no message`);
    return messages;
}

/** Writes the messages into the file of the exchange, one a line. */
function WriteMessages(file: string, messages: readonly string[]): void {
    writeFileSync(ExchangePath(file), messages.join(_lineBreak));
}

/** The operations of each update that C# wrote, after each update passed every check in order. */
function ReadUpdates(): readonly (readonly Operation[])[] {
    const reader = new UpdateReader();
    return ReadMessages("updates.jsonl").map(message => reader.Read(message).Operations);
}

/** The middle of the place that the first update of C# gives the entry of the plus. */
function PlusMiddle(): { readonly Left: number; readonly Top: number } {
    const firstDraw = ReadUpdates()[0] ?? [];
    const places = firstDraw.find((operation): operation is PlacesOperation => operation.Kind === "SetPlaces");
    const plus = places?.Places.find(place => place.Node === _nodes.PlusEntry);

    if (plus === undefined) {
        throw new Error("The first update of C# gives the plus no place");
    }

    return { Left: plus.Left + plus.Width / 2, Top: plus.Top + plus.Height / 2 };
}

await test("the updates of C# pass every check in order and carry each kind of operation and each name", () => {
    const operations = ReadUpdates().flat();
    Assert.deepEqual(new Set(operations.map(operation => operation.Kind)), new Set(OperationKinds));
    Assert.deepEqual(new Set(operations.flatMap(operation => "Role" in operation ? [operation.Role] : [])),
        new Set(ElementRoles));
    Assert.deepEqual(new Set(operations.flatMap(operation => "Direction" in operation ? [operation.Direction] : [])),
        new Set(ContainerDirections));
    Assert.deepEqual(new Set(operations.flatMap(operation => "Alignment" in operation ? [operation.Alignment] : [])),
        new Set(PopUpAlignments));
});

await test("C# sends the input policy of its shell, and one that carries each key, modifier and pointer button", () => {
    const policies = ReadUpdates().flat()
        .filter((operation): operation is InputPolicy => operation.Kind === "SetInputPolicy");
    Assert.deepEqual(policies[0], _shellPolicy);
    const everyName = policies[1];
    Assert.ok(everyName);
    Assert.deepEqual(new Set(everyName.KeyPresses.map(keyPress => keyPress.Key)), new Set(ShellKeys));
    Assert.deepEqual(everyName.KeyPresses[0]?.Modifiers, ShellKeyModifiers);
    Assert.deepEqual(everyName.PointerButtons, PointerButtons);
});

await test("C# draws markup and symbols as text, then adds a tab without redrawing others and changes the page", () => {
    const [firstDraw = [], newTab, pageChange] = ReadUpdates();
    const texts = firstDraw.filter((operation): operation is TextOperation =>
        operation.Kind === "SetText" || operation.Kind === "SetCharacter");
    Assert.deepEqual(texts.filter(text => text.Node === _nodes.TabTitle || text.Node === _nodes.MenuSymbol), [
        { Kind: "SetText", Node: _nodes.TabTitle, Text: "Tab <b>one</b>" },
        { Kind: "SetCharacter", Node: _nodes.MenuSymbol, Character: "\u2261" },
    ]);
    Assert.deepEqual(newTab, [
        { Kind: "MakeText", Node: _nodes.NewTabTitle, Role: "Plain" },
        { Kind: "SetText", Node: _nodes.NewTabTitle, Text: "New Tab" },
        { Kind: "MakeStripEntry", Node: _nodes.NewTabEntry, Content: _nodes.NewTabTitle },
        { Kind: "SetEntries", Node: _nodes.Strip, Entries: [_nodes.TabEntry, _nodes.NewTabEntry, _nodes.PlusEntry] },
        { Kind: "SetSelected", Node: _nodes.TabEntry, Selected: false },
        { Kind: "SetSelected", Node: _nodes.NewTabEntry, Selected: true },
        { Kind: "SetSelected", Node: _nodes.PlusEntry, Selected: false },
    ]);
    Assert.deepEqual(pageChange, [
        { Kind: "MakeText", Node: _nodes.SettingsHeading, Role: "Heading" },
        { Kind: "SetText", Node: _nodes.SettingsHeading, Text: "Settings" },
        {
            Kind: "SetChildren",
            Node: _nodes.PageColumn,
            Children: [{ Node: _nodes.SettingsHeading, Fills: false }, { Node: _nodes.MenuLayers, Fills: false }],
        },
        { Kind: "Discard", Nodes: [_nodes.PageHeading] },
        { Kind: "Focus", Node: _nodes.MenuButton },
        { Kind: "CapturePointer", Node: _nodes.Strip },
    ]);
});

/**
 * The reports of Control+T and the text after it, whose default actions were canceled, and of every key, modifier and
 * pointer button, whose default actions stayed.
 */
function InputReports(): readonly Report[] {
    return [
        { Kind: "KeyPressed", Key: "LetterT", Modifiers: ["Control"], DefaultCanceled: true },
        { Kind: "TextInput", DefaultCanceled: true },
        ...ShellKeys.map(key => ({ Kind: "KeyPressed", Key: key, Modifiers: [], DefaultCanceled: false }) as const),
        { Kind: "KeyPressed", Key: "Other", Modifiers: ShellKeyModifiers, DefaultCanceled: false },
        ...PointerButtons.map(button =>
            ({ Kind: "PointerButtonPressed", PointerButton: button, DefaultCanceled: false }) as const),
    ];
}

await test("the renderer writes a report of each kind for C#, a press on the plus and every input among them", () => {
    const plus = PlusMiddle();
    const entrySize = { Width: 100, Height: 36 } as const;
    const reports: readonly Report[] = [
        {
            Kind: "StripMeasured",
            Node: _nodes.Strip,
            Width: 600,
            Entries: [{ Node: _nodes.TabEntry, ...entrySize }, { Node: _nodes.PlusEntry, ...entrySize }],
            WindowButtonsLeft: 0,
            WindowButtonsRight: 0,
            LeadingWidth: 40,
            TrailingWidth: 60,
        },
        { Kind: "StripPressed", Node: _nodes.Strip, PointerButton: "Left", ...plus, ClickCount: 1 },
        { Kind: "StripMoved", Node: _nodes.Strip, Left: 300, Top: plus.Top, LeftButtonDown: false },
        { Kind: "StripReleased", Node: _nodes.Strip, PointerButton: "Left", ...plus },
        { Kind: "StripCaptureLost", Node: _nodes.Strip },
        { Kind: "Clicked", Node: _nodes.MenuButton },
        { Kind: "ContextRequested", Node: _nodes.MenuButton },
        { Kind: "Edited", Node: _nodes.Search, Text: "<img src=x onerror=alert(1)>" },
        { Kind: "PopUpClosed", Node: _nodes.LanguagePopUp },
        ...InputReports(),
    ];
    Assert.deepEqual(new Set(reports.map(report => report.Kind)), new Set(ReportKinds));
    const writer = new ReportWriter();
    WriteMessages("reports.jsonl", reports.map(report => writer.Write(report)));
});