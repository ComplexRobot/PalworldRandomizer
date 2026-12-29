import Assert from "node:assert/strict";
import { test } from "node:test";
import { ReadGameDataMessage } from "../Renderer/ReadGameDataMessage.ts";
import { ReadGameLists } from "../Renderer/ReadGameLists.ts";
import { AreaCharacters, AreaCount, CharacterCount } from "../UI/Randomizer/TestGameSize.ts";
import { TimesOf } from "../UI/Shared/TestSpeed.ts";
import { ReadLists, SentArea, SentLists, SentPal, SentWords } from "./TestLists.ts";

/** The number of languages of the app. */
const _languageCount = 18;

/** The most characters of the error about a long message that the test takes for a short one. */
const _shortError = 1500;

/** The number of characters from the start of a long message that the error has to repeat. */
const _repeatedCharacters = 500;

/** The milliseconds for which the page may stand still. */
const _limit = 50;

/** How often the test of the speed reads the message. The fastest time counts, because the machine can be busy. */
const _reads = 5;

/** More kinds of work than the bits that a whole number of 32 bits has. */
const _manyKinds = 40;

/** The number of combinations of the three kinds of work in the lists, each of which a character can have or lack. */
const _workCombinations = 8;

/** Parts of the lists with a fault, by what the error has to say about them. */
function Faults(): readonly (readonly [Readonly<Record<string, unknown>>, RegExp])[] {
    return [
        [{ Areas: null }, /field Areas/],
        [{ Areas: SentArea }, /field Areas/],
        [{ Areas: [null] }, /no object/],
        [{ Characters: "PalA" }, /field Characters/],
        [{ Characters: [null] }, /no object/],
        [{ Texts: ["Pal A", null, "Human A"] }, /field Texts/],
        [{ Languages: null }, /field Languages/],
        [{ Names: null }, /field Names/],
        [{ Names: [[0, 2], [1]] }, /one place for each language/],
        [{ Names: [[0, 2], [1, "1"]] }, /one place for each language/],
        [{ Names: [[0, 2], [1, 3]] }, /Texts has no place 3/],
        [{ Names: [[0, 2], [1, -1]] }, /Texts has no place -1/],
        [{ Names: [[0, 2]] }, /Names has no place 1/],
        [{ ElementTypes: null }, /field ElementTypes/],
        [{ ElementTypes: [{ Name: null, Icon: null }] }, /field Name/],
        [{ ElementTypes: [{ Name: "Fire" }] }, /field Icon/],
        [{ WorkKinds: null }, /field WorkKinds/],
        [{ WorkKinds: ["EmitFlame"] }, /no object/],
        [{ WorkKinds: [{ Name: "EmitFlame" }] }, /field Icon/],
        [{ AlphaIcon: undefined }, /field AlphaIcon/],
        [{ NightIcon: undefined }, /field NightIcon/],
        [{ Words: null }, /no object/],
    ];
}

/** Wrong values by the name of their field. */
type FieldFaults = Readonly<Record<string, readonly unknown[]>>;

/** Wrong values of the fields of an area. */
const _areaFaults: FieldFaults = {
    Key: [1], Name: [undefined], Group: [null], Levels: [null, [3, 12], [[3]], [[3, "12"]]],
    Characters: [null, ["0"]],
};

/** Wrong values of the fields of a character. */
const _characterFaults: FieldFaults = {
    Symbol: [null], Group: [1], IsBoss: ["true"], Kind: [undefined, "Alpha", "toString"], Icon: [1, undefined],
    Elements: [null, [null]], IsNocturnal: [undefined, 1], Rarity: [null], Work: [null],
    IsInPalpedia: [undefined, 0], Names: [null],
};

/** Wrong values of the words of a language. */
const _wordFaults: FieldFaults = {
    Alpha: [undefined, 1], Predator: [undefined], HumanBoss: [undefined], TowerBoss: [undefined], Element: [undefined],
    WorkSuitability: [undefined], Level: [undefined], PalpediaNumber: [undefined],
    Elements: [null, ["Fire"], ["Fire", 1]], WorkKinds: [null, ["Kindling"]],
};

/** Asserts that each of the faults gives an error with the name of its field, in lists that hold the changed part. */
function AssertFieldFaults(part: Readonly<Record<string, unknown>>, faults: FieldFaults,
    listsWith: (changed: Readonly<Record<string, unknown>>) => Readonly<Record<string, unknown>>): void {
    Object.entries(faults).forEach(([field, values]) => {
        values.forEach(value => {
            Assert.throws(() => ReadGameLists({ ...SentLists(), ...listsWith({ ...part, [field]: value }) }),
                new RegExp(`field ${field} `), `${field}: ${String(value)}`);
        });
    });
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
    const characters = NumbersTo(CharacterCount);
    const languages = NumbersTo(_languageCount);
    return {
        ...SentLists(),
        Areas: NumbersTo(AreaCount).map(number => ({
            ...SentArea, Key: `Area ${String(number)}`,
            Characters: NumbersTo(AreaCharacters).map(place => number + place),
        })),
        Characters: characters.map(number => ({
            ...SentPal, Symbol: `Character ${String(number)}`, Names: number, Work: number % _workCombinations,
        })),
        Texts: NumbersTo(CharacterCount * _languageCount).map(number => `Made-up name ${String(number)}`),
        Languages: languages.map(language => `language-${String(language)}`),
        Names: characters.map(number => languages.map(language => (language * CharacterCount) + number)),
        Words: Object.fromEntries(languages.map(language => [`language-${String(language)}`, SentWords] as const)),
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

await test("a missing or a wrong field of an area, a character or the words gives an error that names it", () => {
    AssertFieldFaults(SentArea, _areaFaults, area => ({ Areas: [area] }));
    AssertFieldFaults(SentPal, _characterFaults, character => ({ Characters: [character] }));
    AssertFieldFaults(SentWords, _wordFaults, words => ({ Words: Object.fromEntries([["en", words]]) }));
});

await test("a place or a number that no list has gives an error", () => {
    ([
        [{ Areas: [{ ...SentArea, Characters: [3] }] }, /Characters has no place 3/],
        [{ Characters: [{ ...SentPal, Elements: [2] }] }, /ElementTypes has no place 2/],
        [{ Characters: [{ ...SentPal, Work: 8 }] }, /no number 8/],
        [{ Characters: [{ ...SentPal, Work: -1 }] }, /no number -1/],
        [{ Characters: [{ ...SentPal, Work: 0.5 }] }, /no number 0.5/],
    ] as const).forEach(([change, told]) => {
        Assert.throws(() => ReadGameLists({ ...SentLists(), ...change }), told);
    });
});

await test("a character can have the last of more than 32 kinds of work, and an element type new to the app", () => {
    const kinds = NumbersTo(_manyKinds).map(number => `Kind ${String(number)}`);
    const words = { ...SentWords, WorkKinds: kinds, Elements: [null, null, null] };
    const { Characters: [character], Words: read } = ReadGameLists({
        ...SentLists(), WorkKinds: kinds.map(kind => ({ Name: kind, Icon: null })),
        Words: Object.fromEntries([["en", words]]),
        ElementTypes: [{ Name: "Fire", Icon: null }, { Name: "Leaf", Icon: null }, { Name: "New", Icon: "New.png" }],
        Characters: [{ ...SentPal, Elements: [2], Work: (2 ** (_manyKinds - 1)) + 2 }], Areas: [],
    });
    Assert.deepEqual(character?.WorkKinds, ["Kind 1", `Kind ${String(_manyKinds - 1)}`]);
    Assert.deepEqual(character.Elements, ["New"]);
    Assert.equal(read.get("en")?.Elements.get("New"), null);
});

await test("the error of a long message repeats only its start", () => {
    const message = MessageWith({ ...SentLists(), Texts: ["long".repeat(_shortError), 1] });
    Assert.throws(() => ReadGameDataMessage(message), (error: unknown) => error instanceof Error
        && error.message.includes(message.slice(0, _repeatedCharacters)) && error.message.length < _shortError);
});

await test("the page reads the lists of 400 areas and 1,186 characters in 18 languages in less than 50 ms", () => {
    const message = MessageWith(LargeLists());
    const fastest = Math.min(...TimesOf(_reads, () => ReadGameDataMessage(message)));
    Assert.ok(fastest < _limit, `The fastest of ${String(_reads)} reads took ${String(fastest)} ms.`);
});