import Assert from "node:assert/strict";
import { afterEach, test } from "node:test";
import { cleanup, fireEvent } from "@testing-library/react";
import { DistanceOf, DragReach } from "../Shared/TestDrag.ts";
import { HasFocus } from "../Shared/TestFocus.ts";
import { SendPointer } from "../Shared/TestNumberBox.ts";
import { LoseDrag } from "../Shared/TestReleases.ts";
import { TypeAtOnce } from "../Shared/TypeAtOnce.ts";
import type { IRandomizerCommands } from "./IRandomizerCommands.ts";
import type { RandomizerCategory } from "./RandomizerCategory.ts";
import type { SettingValues } from "./SettingValues.ts";
import { Box, DrawCategory, GroupMaximum, GroupMinimum } from "./TestCategory.tsx";
import { DefaultWeights } from "./TestWeights.ts";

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

/** Levels that a level cap limits. */
const _cappedLevels: SettingValues = { LevelScaleMode: "Random", EnableLevelCap: true };

/** A typed minimum of 10, and a drag of the maximum by three steps. */
const _typedMinimum: ITypedDrag = {
    Category: "SpawnGroupSettings", Changes: {}, TypedBox: GroupMinimum, Text: "10", DraggedBox: GroupMaximum,
    Steps: 3, Shown: ["10", "13"], Values: { GroupMin: 10, GroupMax: 13 },
};

/** A typed level cap of 90, and a drag of the greatest level by twenty steps. */
const _typedCap: ITypedDrag = {
    Category: "LevelAdjustment", Changes: _cappedLevels, TypedBox: "Level Cap: Level", Text: "90",
    DraggedBox: "Level Range: Maximum", Steps: 20, Shown: ["90", "85"], Values: { LevelCap: 90, RandomLevelMax: 85 },
};

/** Entries that change the number that the user then drags or its limits, or that the drag would replace. */
const _typedDrags: readonly ITypedDrag[] = [
    _typedMinimum,
    { ..._typedMinimum, TypedBox: GroupMaximum, Text: "20", DraggedBox: GroupMinimum, Steps: 7, Shown: ["20", "8"],
        Values: { GroupMin: 8, GroupMax: 20 } },
    _typedCap,
    { ..._typedCap, Text: "40", Steps: -5, Shown: ["40", "35"], Values: { LevelCap: 40, RandomLevelMax: 35 } },
    { Category: "Probability", Changes: {}, TypedBox: "Weight Of Each Rarity: Rarity 1", Text: "80",
        DraggedBox: "Weight Of Each Rarity: Rarity 2", Steps: 1, Shown: ["80", "61"],
        Values: { WeightCustom: DefaultWeights.with(1, 80).with(2, 61) } },
];

/** The kinds of pointers that drag a number. */
const _pointerTypes: readonly string[] = ["mouse", "pen", "touch"];

/** The values that the randomizer has for the settings of the names. */
function ValuesOf(randomizer: IRandomizerCommands, names: SettingValues): SettingValues {
    return Object.fromEntries(Object.entries(randomizer.State.getState().Values).filter(([name]) => name in names));
}

/** Types the text into the box and stays in it. */
function TypeInto(name: string, text: string): void {
    Box(name).focus();
    TypeAtOnce(Box(name), text);
}

/** Presses the pointer on the box and moves it across. Only a finger leaves the focus where it was. */
function DragBox(name: string, pointerType: string, distance: number): void {
    SendPointer("pointerDown", Box(name), pointerType, 0);

    if (pointerType !== "touch") {
        fireEvent.mouseDown(Box(name));
    }

    SendPointer("pointerMove", Box(name), pointerType, distance);
}

/** What the boxes of the entry and of the drag show. */
function ShownIn({ TypedBox: typed, DraggedBox: dragged }: ITypedDrag): readonly string[] {
    return [Box(typed).value, Box(dragged).value];
}

/** Requires that the entry counts first and that the drag by the pointer starts from what holds after it. */
function RequireBoth(typedDrag: ITypedDrag, pointerType: string): void {
    const { TypedBox: typed, Text: text, DraggedBox: dragged, Steps: steps, Values: values } = typedDrag;
    const message = `${text} in ${typed}, ${pointerType}`;
    const randomizer = DrawCategory(typedDrag.Category, typedDrag.Changes);
    TypeInto(typed, text);
    DragBox(dragged, pointerType, DistanceOf(steps));
    Assert.deepEqual(ShownIn(typedDrag), typedDrag.Shown, message);
    SendPointer("pointerUp", Box(dragged), pointerType, DistanceOf(steps));
    Assert.deepEqual(ShownIn(typedDrag), typedDrag.Shown, message);
    Assert.deepEqual(ValuesOf(randomizer, values), values, message);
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
        const randomizer = DrawCategory(_typedMinimum.Category);
        TypeInto(GroupMinimum, "10");
        DragBox(GroupMaximum, "touch", DistanceOf(3));
        Assert.equal(Box(GroupMaximum).value, "13", end);

        if (end === "pointerCancel") {
            LoseDrag(end, Box(GroupMaximum).parentElement ?? Box(GroupMaximum));
        } else {
            const press: KeyboardEventInit = { key: end };
            fireEvent.keyDown(Box(GroupMinimum), press);
        }

        Assert.deepEqual(ShownIn(_typedMinimum), ["10", "10"], end);
        Assert.deepEqual(ValuesOf(randomizer, _typedMinimum.Values), { GroupMin: 10, GroupMax: 10 }, end);
        cleanup();
    });
});

await test("an entry stays unfinished while a finger on another number does not drag it", () => {
    const randomizer = DrawCategory(_typedMinimum.Category);
    TypeInto(GroupMinimum, "10");
    DragBox(GroupMaximum, "touch", DragReach);
    SendPointer("pointerUp", Box(GroupMaximum), "touch", DragReach);
    Assert.deepEqual(ShownIn(_typedMinimum), ["10", "3"]);
    Assert.deepEqual(ValuesOf(randomizer, _typedMinimum.Values), { GroupMin: 1, GroupMax: 3 });
});