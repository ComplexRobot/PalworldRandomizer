import Assert from "node:assert/strict";
import { test } from "node:test";
import { ReadGameDataMessage } from "../Renderer/ReadGameDataMessage.ts";
import { ReadGameLists } from "../Renderer/ReadGameLists.ts";
import { ReadLists, SentLists } from "./TestLists.ts";

/** The number of areas of the real game. */
const _areaCount = 400;

/** The number of characters of the real game. */
const _characterCount = 1186;

/** The number of languages of the app. */
const _languageCount = 17;

/** The most characters of the error about a long message that the test takes for a short one. */
const _shortError = 1500;

/** The milliseconds for which the page may stand still. */
const _limit = 50;

/** How often the test of the speed reads the message. The fastest time counts, because the machine can be busy. */
const _reads = 5;

/** An area without a fault. */
const _area: Readonly<Record<string, string>> = { Key: "A", Name: "A", Group: "RandomizeField" };

/** A character without a fault. */
const _character: Readonly<Record<string, string | boolean>> = {
    Symbol: "A", Group: "SpawnPals", IsBoss: false, Icon: "A.png",
};

/** Parts of the lists with a fault, by what the error has to say about them. */
function Faults(): readonly (readonly [Readonly<Record<string, unknown>>, RegExp])[] {
    return [
        [{ Areas: null }, /field Areas/],
        [{ Areas: _area }, /field Areas/],
        [{ Areas: [null] }, /no object/],
        [{ Areas: [{ ..._area, Key: 1 }] }, /field Key/],
        [{ Areas: [{ ..._area, Name: undefined }] }, /field Name/],
        [{ Areas: [{ ..._area, Group: null }] }, /field Group/],
        [{ Characters: "PalA" }, /field Characters/],
        [{ Characters: [{ ..._character, Symbol: null }] }, /field Symbol/],
        [{ Characters: [{ ..._character, Group: 1 }] }, /field Group/],
        [{ Characters: [{ ..._character, IsBoss: "true" }] }, /field IsBoss/],
        [{ Characters: [{ ..._character, Icon: 1 }] }, /field Icon/],
        [{ Characters: [{ ..._character, Icon: undefined }] }, /field Icon/],
        [{ Texts: ["Pal A", null, "Human A"] }, /field Texts/],
        [{ Names: null }, /no object/],
        [{ Names: Object.fromEntries([["en", null]]) }, /language en/],
        [{ Names: Object.fromEntries([["en", [0, 0, 1]], ["ja", [2, 2]]]) }, /language ja/],
        [{ Names: Object.fromEntries([["en", [0, 0, 3]]]) }, /place 3/],
        [{ Names: Object.fromEntries([["en", [0, 0, -1]]]) }, /place -1/],
        [{ Names: Object.fromEntries([["en", [0, 0, "1"]]]) }, /place "1"/],
    ];
}

/** The JSON text of the message that hands over the lists. */
function MessageWith(lists: unknown): string {
    return JSON.stringify({ Kind: "Ready", Request: 1, GameVersion: "1.2.3.4", Lists: lists });
}

/** The numbers from 0, as many as the count says. */
function NumbersTo(count: number): readonly number[] {
    return Array.from(Array(count).keys());
}

/**
 * The lists of a made-up game with the size of the real one, as .NET writes them. Each name is another one, although
 * most of the real ones are the same.
 */
function LargeLists(): unknown {
    const characters = NumbersTo(_characterCount);
    return {
        Areas: NumbersTo(_areaCount).map(number => ({ ..._area, Key: `Area ${String(number)}` })),
        Characters: characters.map(number => ({ ..._character, Symbol: `Character ${String(number)}` })),
        Texts: NumbersTo(_characterCount * _languageCount).map(number => `Made-up name ${String(number)}`),
        Names: Object.fromEntries(NumbersTo(_languageCount).map(language => [
            `language-${String(language)}`, characters.map(number => (language * _characterCount) + number),
        ] as const)),
    };
}

await test("the page reads each area and each character with its names, and null for what it lacks", () => {
    Assert.deepEqual(ReadGameLists(SentLists()), ReadLists());
});

await test("lists with a missing or a wrong part give an error that names it", () => {
    Faults().forEach(([change, told]) => {
        Assert.throws(() => ReadGameLists({ ...SentLists(), ...change }), told);
    });
    [null, "Lists", 1].forEach(value => {
        Assert.throws(() => ReadGameLists(value), /no object/);
    });
});

await test("the error of a long message repeats only its start", () => {
    const message = MessageWith({ ...SentLists(), Texts: ["long".repeat(_shortError), 1] });
    Assert.throws(() => ReadGameDataMessage(message), (error: unknown) => error instanceof Error
        && error.message.includes(message.slice(0, 500)) && error.message.length < _shortError);
});

await test("the page reads the lists of 400 areas and 1,186 characters in 17 languages in less than 50 ms", () => {
    const message = MessageWith(LargeLists());
    const times = NumbersTo(_reads).map(() => {
        const start = performance.now();
        ReadGameDataMessage(message);
        return performance.now() - start;
    });
    const fastest = Math.min(...times);
    Assert.ok(fastest < _limit, `The fastest of ${String(_reads)} reads took ${String(fastest)} ms.`);
});