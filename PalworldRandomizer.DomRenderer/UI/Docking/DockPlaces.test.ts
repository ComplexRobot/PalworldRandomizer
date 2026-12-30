import Assert from "node:assert/strict";
import { test } from "node:test";
import type { Area } from "../Shared/Area.ts";
import type { Arrangement } from "./Arrangement.ts";
import { PartNames, TakeOut } from "./ArrangementRules.ts";
import { DockPlaceAt } from "./DockPlaces.ts";
import type { IAreaSize } from "./IAreaSize.ts";
import type { IDockPlace } from "./IDockPlace.ts";
import { MovePart, PlacesFor } from "./MoveRules.ts";
import { PartPlace } from "./PartPlaces.ts";
import { FittedTo } from "./SmallArea.ts";
import { Column, Hiding, NewGenerateArrangement, Part, Row } from "./TestArrangements.ts";
import { PixelsOf } from "./TestLengths.ts";
import { TestRem } from "./TestRem.ts";

/** The least width and height of what a finger hits in the tests, in pixels. */
const _leastTarget = 24;

/** The pixels between two points at which a test tries the pointer. */
const _step = 8;

/** How many of these points in a row lie in each area that is as wide as the least target. */
const _pointsOfFinger = _leastTarget / _step;

/** The panels that the tests move. */
const _panels: readonly string[] = ["Status", "Results"];

/** The width and the height in pixels of a wide area and of a small one. */
const _areas: readonly (readonly [number, number])[] = [[1000, 600], [480, 300]];

/** The size in rem of a page without room for all parts. */
const _smallPage: IAreaSize = { Width: 25, Height: 15 };

/** The area with the left, the top, the width and the height. */
function AreaOf(left: number, top: number, width: number, height: number): Area {
    return { left, top, right: left + width, bottom: top + height };
}

/** The numbers from 0 up, as many as the count tells. */
function Counts(count: number): readonly number[] {
    return [...Array(count).keys()];
}

/**
 * The place at the point for the moved part of the arrangement, when the area shows the arrangement as the last one
 * says.
 */
function PlaceIn(whole: Area, arrangement: Arrangement, moved: string, left: number, top: number, shown = arrangement) {
    return PlaceFinder(whole, arrangement, moved, shown)(left, top);
}

/** The same for each point, with the areas of the parts measured once. */
function PlaceFinder(whole: Area, arrangement: Arrangement, moved: string, shown: Arrangement) {
    const [width, height] = [whole.right - whole.left, whole.bottom - whole.top];
    const parts = PartNames(shown).map(name => {
        const { Place: place } = PartPlace(shown, name);
        return {
            Name: name,
            Area: AreaOf(whole.left + PixelsOf(place.Left, width), whole.top + PixelsOf(place.Top, height),
                PixelsOf(place.Width, width), PixelsOf(place.Height, height)),
        };
    });
    return (left: number, top: number) =>
        DockPlaceAt({ Left: left, Top: top }, whole, parts, arrangement, moved, _leastTarget);
}

/**
 * What the release of the moved part makes of the arrangement at each point of a grid over an area of the size, row by
 * row, as texts, which are empty where nothing changes. The area shows the arrangement as the last one says.
 */
function Releases(width: number, height: number, arrangement: Arrangement, moved: string,
    shown = arrangement): readonly (readonly string[])[] {
    const find = PlaceFinder(AreaOf(0, 0, width, height), arrangement, moved, shown);
    const texts = new Map<string, string>();
    return Counts(Math.floor(height / _step)).map(down => Counts(Math.floor(width / _step)).map(across => {
        const place = find((across + 0.5) * _step, (down + 0.5) * _step);

        if (place === null) {
            return "";
        }

        const key = `${place.Neighbor ?? ""} ${place.Edge}`;
        const text = texts.get(key) ?? JSON.stringify(MovePart(arrangement, moved, place));
        texts.set(key, text);
        return text;
    }));
}

/** Whether a square as large as what a finger hits gives the release at each of its points. */
function IsInReach(releases: readonly (readonly string[])[], release: string): boolean {
    const counts = Counts(_pointsOfFinger);
    const finger = counts.flatMap(below => counts.map(beside => [below, beside] as const));
    return Counts(releases.length).some(down => Counts(releases[down]?.length ?? 0).some(across =>
        finger.every(([below, beside]) => releases[down + below]?.[across + beside] === release)));
}

/** The places of the moved part that no finger reaches with the releases. */
function MissedPlaces(arrangement: Arrangement, moved: string,
    releases: readonly (readonly string[])[]): readonly IDockPlace[] {
    return PlacesFor(arrangement, moved).filter(place =>
        !IsInReach(releases, JSON.stringify(MovePart(arrangement, moved, place))));
}

/** Each place of a panel that no finger reaches in the arrangement, with the panel and the width of the area. */
function MissedInAreas(arrangement: Arrangement): readonly string[] {
    return _areas.flatMap(([width, height]) => _panels.flatMap(moved =>
        MissedPlaces(arrangement, moved, Releases(width, height, arrangement, moved))
            .map(place => `${moved} at ${JSON.stringify(place)}, ${String(width)} wide`)));
}

await test("a finger reaches each place of a panel, also beside a narrow panel and a strip", () => {
    const wide = NewGenerateArrangement();
    const three = Row(1, Column(0.5, Part("List", 0.5), Part("Status", 0.5)), Part("Main", 0.25),
        Part("Results", 0.25));
    const arrangements = [
        wide, NewGenerateArrangement(0.1, 0.05), Hiding(wide, "Status"), Hiding(wide, "Results"),
        Row(1, Column(0.1, Part("Status", 0.5), Part("Results", 0.5)), Part("Main", 0.9)),
        Hiding(three, "List", "Status"),
    ];
    arrangements.forEach((arrangement, index) => {
        Assert.deepEqual(MissedInAreas(arrangement), [], `arrangement ${String(index)}`);
    });
});

await test("a finger reaches each place of a panel that covers the main part among the strips of a small page", () => {
    const wide = NewGenerateArrangement();
    const [width, height] = [_smallPage.Width * TestRem, _smallPage.Height * TestRem];
    _panels.forEach(moved => {
        PlacesFor(wide, moved).forEach(place => {
            const arrangement = MovePart(wide, moved, place);
            const shown = TakeOut(FittedTo(_smallPage, arrangement, _panels), moved);
            const releases = Releases(width, height, arrangement, moved, shown);
            Assert.deepEqual(MissedPlaces(arrangement, moved, releases), [], `${moved} at ${JSON.stringify(place)}`);
        });
    });
});

await test("a band along each edge of the whole stands for this edge, also over the moved panel", () => {
    const whole = AreaOf(100, 50, 1000, 600);
    const generate = NewGenerateArrangement();
    Assert.deepEqual(PlaceIn(whole, generate, "Results", 101, 400), { Neighbor: null, Edge: "Left" });
    Assert.deepEqual(PlaceIn(whole, generate, "Results", 1099, 400), { Neighbor: null, Edge: "Right" });
    Assert.deepEqual(PlaceIn(whole, generate, "Results", 1000, 51), { Neighbor: null, Edge: "Top" });
    Assert.deepEqual(PlaceIn(whole, generate, "Results", 500, 649), { Neighbor: null, Edge: "Bottom" });
});

await test("the outer quarters of a part stand for its ends, and the middle for the nearer of its other sides", () => {
    const whole = AreaOf(0, 0, 1000, 600);
    const generate = NewGenerateArrangement();
    const edges = [[100, 400], [700, 400], [375, 200], [375, 500]]
        .map(([left = 0, top = 0]) => PlaceIn(whole, generate, "Results", left, top));
    Assert.deepEqual(edges, [
        { Neighbor: "Main", Edge: "Left" },
        { Neighbor: "Main", Edge: "Right" },
        { Neighbor: "Main", Edge: "Top" },
        { Neighbor: "Main", Edge: "Bottom" },
    ]);
});

await test("the moved panel itself and the outside of the whole stand for no place", () => {
    const whole = AreaOf(100, 50, 1000, 600);
    const generate = NewGenerateArrangement();
    [[1000, 400], [99, 400], [1100, 400], [500, 49], [500, 650]].forEach(([left = 0, top = 0]) => {
        Assert.equal(PlaceIn(whole, generate, "Results", left, top), null);
    });
});