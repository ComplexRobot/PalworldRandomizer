import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import EnglishTexts from "../../../PalworldRandomizer.Core/Metadata/Locales/en.yml";
import { TypeAtOnce } from "../GameFiles/TypeAtOnce.ts";
import { RandomizerSettingsPage } from "../Pages/RandomizerSettingsPage.tsx";
import { HasFocus } from "../Shared/TestFocus.ts";
import { TestPointer } from "../Shared/TestPointer.ts";
import { LoseDrag } from "../Shared/TestReleases.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import type { SettingValues } from "./SettingValues.ts";
import { NewRandomizer } from "./TestRandomizerStore.ts";

/** A number that the user types without leaving its box, and the drag of another one right after it. */
interface ITypedDrag {
    /** The category that shows both numbers. */
    readonly Category: RandomizerCategory;

    /** The changes of the default values before the entry. */
    readonly Changes: SettingValues;

    /** The accessible name of the box with the entry. */
    readonly TypedBox: string;

    /** The typed text. */
    readonly Text: string;

    /** The accessible name of the box that the user drags. */
    readonly DraggedBox: string;

    /** How many steps the drag goes to the right, or to the left with a minus. */
    readonly Steps: number;

    /** The numbers that both boxes show after the drag, first the typed one. */
    readonly Shown: readonly [string, string];

    /** The values of the settings after the drag. */
    readonly Values: SettingValues;
}

/** How far the pointer goes before the number changes. */
const _reach = 8;

/** How far the pointer goes for each step. */
const _stepWidth = 4;

/** The lower end of a range of 1 to 3. */
const _minimum = "Randomized Group Size: Minimum";

/** The upper end of the range. */
const _maximum = "Randomized Group Size: Maximum";

/** Levels that a level cap limits. */
const _cappedLevels: SettingValues = { LevelScaleMode: "Random", EnableLevelCap: true };

/** A typed minimum of 10, and a drag of the maximum by three steps. */
const _typedMinimum: ITypedDrag = {
    Category: "SpawnGroupSettings", Changes: {}, TypedBox: _minimum, Text: "10", DraggedBox: _maximum, Steps: 3,
    Shown: ["10", "13"], Values: { GroupMin: 10, GroupMax: 13 },
};

/** Entries that change the number that the user then drags or its limits, or that the drag would replace. */
const _typedDrags: readonly ITypedDrag[] = [
    _typedMinimum,
    { ..._typedMinimum, TypedBox: _maximum, Text: "20", DraggedBox: _minimum, Steps: 7, Shown: ["20", "8"],
        Values: { GroupMin: 8, GroupMax: 20 } },
    { Category: "LevelAdjustment", Changes: _cappedLevels, TypedBox: "Level Cap: Level", Text: "90",
        DraggedBox: "Level Range: Maximum", Steps: 20, Shown: ["90", "85"],
        Values: { LevelCap: 90, RandomLevelMax: 85 } },
    { Category: "LevelAdjustment", Changes: _cappedLevels, TypedBox: "Level Cap: Level", Text: "40",
        DraggedBox: "Level Range: Maximum", Steps: -5, Shown: ["40", "35"],
        Values: { LevelCap: 40, RandomLevelMax: 35 } },
    { Category: "Probability", Changes: {}, TypedBox: "Weight Of Each Rarity: Rarity 1", Text: "80",
        DraggedBox: "Weight Of Each Rarity: Rarity 2", Steps: 1, Shown: ["80", "61"],
        Values: { WeightCustom: [0, 80, 61, 60, 25, 25, 10, 10, 5, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1] } },
];

/** The kinds of pointers that drag a number. */
const _pointerTypes: readonly string[] = ["mouse", "pen", "touch"];

/** Draws the category of the entry, and returns a function that gives the values of the settings of the names. */
function DrawCategory({ Category: category, Changes: changes }: ITypedDrag): (names: SettingValues) => SettingValues {
    const randomizer = NewRandomizer(changes);
    render(<RandomizerSettingsPage Category={category} Randomizer={randomizer} Texts={EnglishTexts} />);
    return names => Object.fromEntries(Object.entries(randomizer.State.getState().Values)
        .filter(([name]) => name in names));
}

/** The number box with the accessible name. */
function Box(name: string): HTMLInputElement {
    return screen.getByLabelText<HTMLInputElement>(name);
}

/** Types the text into the box and stays in it. */
function TypeInto(name: string, text: string): void {
    Box(name).focus();
    TypeAtOnce(Box(name), text);
}

/** Sends the box an event of the pointer of the type, which is at the distance across from its press. */
function Send(event: "pointerDown" | "pointerMove" | "pointerUp", name: string, pointerType: string,
    distance: number): void {
    const details: PointerEventInit = {
        ...TestPointer, pointerType, clientX: 100 + distance, button: event === "pointerMove" ? -1 : 0,
        buttons: event === "pointerUp" ? 0 : 1,
    };
    fireEvent[event](Box(name), details);
}

/** How far across the pointer goes for the steps. */
function DistanceOf(steps: number): number {
    return Math.sign(steps) * _reach + steps * _stepWidth;
}

/** Presses the pointer on the box and moves it across. Only a finger leaves the focus where it was. */
function DragBox(name: string, pointerType: string, distance: number): void {
    Send("pointerDown", name, pointerType, 0);

    if (pointerType !== "touch") {
        fireEvent.mouseDown(Box(name));
    }

    Send("pointerMove", name, pointerType, distance);
}

/** What the boxes of the entry and of the drag show. */
function ShownIn({ TypedBox: typed, DraggedBox: dragged }: ITypedDrag): readonly string[] {
    return [Box(typed).value, Box(dragged).value];
}

/** Requires that the entry counts first and that the drag by the pointer starts from what holds after it. */
function RequireBoth(typedDrag: ITypedDrag, pointerType: string): void {
    const { TypedBox: typed, Text: text, DraggedBox: dragged, Steps: steps, Values: values } = typedDrag;
    const message = `${text} in ${typed}, ${pointerType}`;
    const valuesOf = DrawCategory(typedDrag);
    TypeInto(typed, text);
    DragBox(dragged, pointerType, DistanceOf(steps));
    Assert.deepEqual(ShownIn(typedDrag), typedDrag.Shown, message);
    Send("pointerUp", dragged, pointerType, DistanceOf(steps));
    Assert.deepEqual(ShownIn(typedDrag), typedDrag.Shown, message);
    Assert.deepEqual(valuesOf(values), values, message);
    Assert.equal(HasFocus(Box(pointerType === "touch" ? typed : dragged)), true, message);
    cleanup();
}

afterEach(cleanup);

await test("an unfinished entry counts before the drag of another number, which starts from what then holds", () => {
    _typedDrags.forEach(typedDrag => {
        _pointerTypes.forEach(pointerType => {
            RequireBoth(typedDrag, pointerType);
        });
    });
});

await test("Escape and a browser that takes the finger bring back the start of the drag and keep the entry", () => {
    ["Escape", "pointerCancel"].forEach(end => {
        const valuesOf = DrawCategory(_typedMinimum);
        TypeInto(_minimum, "10");
        DragBox(_maximum, "touch", DistanceOf(3));
        Assert.equal(Box(_maximum).value, "13", end);

        if (end === "pointerCancel") {
            LoseDrag(end, Box(_maximum).parentElement ?? Box(_maximum));
        } else {
            const press: KeyboardEventInit = { key: end };
            fireEvent.keyDown(Box(_minimum), press);
        }

        Assert.deepEqual(ShownIn(_typedMinimum), ["10", "10"], end);
        Assert.deepEqual(valuesOf(_typedMinimum.Values), { GroupMin: 10, GroupMax: 10 }, end);
        cleanup();
    });
});

await test("an entry stays unfinished while a finger on another number does not drag it", () => {
    const valuesOf = DrawCategory(_typedMinimum);
    TypeInto(_minimum, "10");
    DragBox(_maximum, "touch", _reach);
    Send("pointerUp", _maximum, "touch", _reach);
    Assert.deepEqual(ShownIn(_typedMinimum), ["10", "3"]);
    Assert.deepEqual(valuesOf(_typedMinimum.Values), { GroupMin: 1, GroupMax: 3 });
});