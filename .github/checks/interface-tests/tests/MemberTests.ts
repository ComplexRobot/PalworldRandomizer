import { Overlap } from "../page/Boxes.ts";
import { IsReadable } from "../page/Colors.ts";
import { Found } from "../page/Found.ts";
import type { ITest } from "../page/ITest.ts";
import { MadeUpGerman } from "../page/Languages.ts";
import { LayoutFaults } from "../page/LayoutFaults.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import { Button, Count, Focus, HasRing, Main, Need, NeedAs, Page, Plus, Shown, TextOf } from "../page/Looks.ts";
import {
    ActiveFilter, ActiveFilters, ClearSearch, FilterValue, GroupNames, GroupState, GroupSwitch, InCategory,
    MemberSearch, OpenGroups, PressGroup, Search, ShowFilters, ShownSwitch,
} from "../page/MemberLooks.ts";
import { OpenTabs } from "../page/OpenTabs.ts";
import { PreventsZoom } from "../page/PhoneZoom.ts";
import { ByFinger, ByMouse, ByScript } from "../page/Press.ts";
import { RandomizerFile } from "../page/SavedFiles.ts";
import {
    AllInView, CategoryPart, HasPicture, IsInView, OpenCategory, OpenRandomizer, ShowsSome, StateOf, Tile, Tiles,
    Titles,
} from "../page/SettingRows.ts";
import { FileBox } from "../page/SetupPage.ts";
import { TabTo } from "../page/TabTo.ts";
import { type TestApp, UsualTextSize } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest, See, Still } from "../page/Waiting.ts";
import { WithContrast } from "../page/WithContrast.ts";

/** The titles of the Pals of the made-up game in the order of the Palpedia. */
const _pals = "Lamball | Cattiva | Foxparks | Nox";

/** The groups of the test that reads tiles of each kind, in the order in which it opens them. */
const _groups = ["SpawnAdditionalSymbols", "SpawnPredators", "SpawnAlphas", "SpawnTowerBosses", "SpawnHumans",
    "SpawnPals"] as const;

/** The most presses of Tab that lead from one control of the filters to the next one that the test uses. */
const _mostTabs = 30;

/** The number of states that the made-up .NET tells of the game files: testing, loading and ready. */
const _gameStates = 3;

/** Opens the settings of the randomizer and the category with a list. */
function OpenList(app: TestApp, category = "PossiblePalSpawns", press = ByScript(app)): Promise<void> {
    return OpenRandomizer(app, category, press);
}

/** Whether the parts of the tile cover each other. */
function IsOver(first: Element | null, second: Element | null): boolean {
    return first !== null && second !== null
        && Overlap(first.getBoundingClientRect(), second.getBoundingClientRect());
}

/** Opens every group by a script at once, so that the engine lays out the long page a single time. */
async function OpenEachGroup(): Promise<void> {
    Shown(".group-button", CategoryPart()).forEach(button => {
        button.click();
    });
    await Rest();
}

/** The members that the user switched, by their groups, as the app saved them. */
function ChangedMembers(app: TestApp): () => string {
    return () => JSON.stringify(app.Saved(RandomizerFile).ChangedMembers ?? {});
}

/** What tells how the switch of the group stands, without its color. */
function SwitchShape(name: string): string {
    const control = Found(GroupSwitch(name), `the switch of ${name}`);
    const { width, height } = getComputedStyle(control, "::before");
    return [width, height, getComputedStyle(control).justifyContent].join(" ");
}

/** Whether the box of the tile has a tick, by which the user sees that it is on. */
function HasTick(name: string): boolean {
    const tile = Tile(name)();
    return tile !== null && !["none", "normal"].includes(getComputedStyle(tile, "::after").content);
}

/** How the icon of the tile looks, and whether its box has a tick. */
function TileLook(name: string): string {
    const icon = Tile(name)()?.querySelector(".game-icon") ?? null;

    if (icon === null) {
        return "no tile with an icon";
    }

    const { filter, opacity } = getComputedStyle(icon);
    return `${HasTick(name) ? "tick" : "no tick"} ${filter} ${opacity}`;
}

/** What draws the symbol for the choice beside the word of the filter value. */
function ChoiceMark(word: string): string {
    const value = Found(FilterValue(word), `the filter value ${word}`);
    return Found(() => value.querySelector(".choice-mark"), `the symbol of the filter value ${word}`).innerHTML;
}

/** The number of tiles that show a loaded picture of their icon. */
function PictureCount(): number {
    return Tiles().filter(HasPicture).length;
}

/** The number of tiles that stand beside each other in the first line. */
function Columns(): number {
    const tops = Tiles().map(tile => Math.round(tile.getBoundingClientRect().top));
    return tops.filter(top => top === tops[0]).length;
}

/** The place of the tile with the focus among the tiles, with a word when it lies out of view or has no ring. */
function FocusedTile(): string {
    const place = Tiles().findIndex(tile => tile === document.activeElement);
    const tile = Tiles()[place];
    const fits = tile !== undefined
        && (IsInView(tile) || tile.offsetHeight > Main().clientHeight - 8 && ShowsSome(tile));
    return `${String(place)}${fits ? "" : " out of view"}${HasRing() ? "" : " without a ring"}`;
}

/**
 * The tests of the lists of areas and characters. A test of the logic has no layout, loads no picture and scrolls
 * nothing, so it cannot show which tiles the user sees, what a click on them hits and where the keys lead.
 */
export const MemberTests: readonly ITest[] = [
    {
        Name: "a click on a tile turns one Pal off, its group shows that, and the choice is there at the next start",

        /** Turns members and groups off and on. */
        async Run(app) {
            await OpenList(app);
            await app.Step("the groups are closed at first", null, [OpenGroups, ""], [() => Tiles().length, 0]);
            await app.Step("a group opens",
                () => PressGroup(app, "SpawnPals", true, ByMouse(app)), [Titles, _pals],
                [GroupState("SpawnPals"), "on"], [ChangedMembers(app), "{}"]);
            await app.Step("a click turns one off", () => app.Click(Tile("Cattiva")),
                [() => StateOf(Tile("Cattiva")()), "off"], [() => HasTick("Cattiva"), false],
                [() => StateOf(Tile("Nox")()), "on"], [() => HasTick("Nox"), true],
                [GroupState("SpawnPals"), "mixed"], [ChangedMembers(app), "{\"SpawnPals\":[\"PinkCat\"]}"]);
            const mixed = SwitchShape("SpawnPals");
            await app.Step("a click on the mixed switch turns all on", () => app.Click(GroupSwitch("SpawnPals")),
                [GroupState("SpawnPals"), "on"], [() => StateOf(Tile("Cattiva")()), "on"], [ChangedMembers(app), "{}"]);
            const on = SwitchShape("SpawnPals");
            await app.Step("the group is off with its last member", async () => {
                for (const name of _pals.split(" | ")) {
                    await app.Click(Tile(name));
                }
            }, [GroupState("SpawnPals"), "off"]);
            await app.Step("the thumb of the switch tells on, mixed and off apart", null,
                [() => new Set([on, mixed, SwitchShape("SpawnPals")]).size, 3]);
            await app.Step("one member is on again", () => app.Click(Tile("Nox")), [GroupState("SpawnPals"), "mixed"]);
            await app.Step("the group closes", () => PressGroup(app, "SpawnPals", false, ByMouse(app)),
                [() => Tiles().length, 0], [GroupState("SpawnPals"), "mixed"]);
            await app.Restart();
            await OpenList(app);
            await app.Step("the next start", () => PressGroup(app, "SpawnPals"), [GroupState("SpawnPals"), "mixed"],
                [() => Tiles().map(StateOf).join(" "), "off off off on"]);
        },
    },
    {
        Name: "a finger opens a group, turns a Pal off, sorts, filters and searches on a phone",
        HasTouch: true,
        World: { Size: [390, 700] },

        /** Uses the lists by taps alone. */
        async Run(app) {
            await OpenList(app, "PossiblePalSpawns", ByFinger(app));
            await app.Step("a group opens", () => PressGroup(app, "SpawnPals", true, ByFinger(app)), [Titles, _pals]);
            await app.Step("a tap turns one off", () => app.Tap(Tile("Cattiva")),
                [() => StateOf(Tile("Cattiva")()), "off"], [GroupState("SpawnPals"), "mixed"]);
            await app.Step("the order turns around", () => app.Tap(InCategory(".reverse-button")),
                [Titles, "Nox | Foxparks | Cattiva | Lamball"]);
            await ShowFilters(app, true, ByFinger(app));

            for (const [name, titles] of [["Included", "Nox"], ["Excluded", "Foxparks | Cattiva | Lamball"],
                ["No", "Nox | Foxparks | Cattiva | Lamball"]] as const) {
                await app.Step(`a tap on a filter: ${name}`, () => app.Tap(FilterValue(Words("NocturnalFilterName"))),
                    [() => FilterValue(Words("NocturnalFilterName"))()?.ariaLabel,
                        Words(`${name}ChoiceName`, Words("NocturnalFilterName"))],
                    [() => Titles().split(" | ").filter(title => _pals.includes(title))
                        .slice(0, titles.split(" | ").length)
                        .join(" | "), titles]);
            }

            await app.Step("a tap into the search", () => app.Tap(MemberSearch),
                [() => document.activeElement === MemberSearch(), true]);
            await app.Step("a text", () => app.Put("catt"), [Titles, "Cattiva"]);
            await app.Detail("the texts of the tools do not make a phone zoom", null,
                [() => [MemberSearch(), Need(".select-box", CategoryPart())].every(PreventsZoom), true]);
        },
    },
    {
        World: { Size: [1280, 1500] },
        Name: "each tile shows its icon, its names, its element types and its kind, and no mark covers a name",

        /** Reads the tiles of each group. */
        async Run(app) {
            await OpenList(app);
            await app.Step("the groups open", async () => {
                for (const name of _groups) {
                    await PressGroup(app, name);
                }
            }, [() => Tiles().length, 10]);
            await app.Step("the pictures load, except for the two that are missing", null, [PictureCount, 8],
                [() => Shown(".missing-icon", CategoryPart()).length, 2]);
            await app.Step("a Pal has its name and its symbol", null,
                [() => TextOf(Tile("Cattiva")()?.querySelector(".member-title")), "Cattiva"],
                [() => Tile("Cattiva")()?.querySelector("[lang]")?.getAttribute("lang"), "en"],
                [() => Tile("PinkCat")() === Tile("Cattiva")(), true]);
            await app.Step("a member without a name shows its symbol as the title", null,
                [() => Tile("Unknown_Symbol")()?.querySelector(".member-title")?.textContent.includes("Unknown"), true],
                [() => Tile("Unknown_Symbol")()?.querySelector(".member-symbol") === null, true]);
            await app.Step("a reader hears the names, the kind and the types", null,
                [() => Tile("BOSS_NightFox")()?.ariaLabel, "Nox, BOSS_NightFox, Alpha, Fire, Grass"]);
            await app.Step("an alpha has its symbol and the others their words", null,
                [() => Shown(".alpha-mark", CategoryPart()).map(mark => mark.title).join(), "Alpha,Alpha,Alpha,Alpha"],
                [() => [...new Set(Shown(".kind-word", CategoryPart()).map(TextOf))].join(), "Tower,Rampaging"]);
            await app.Detail("no mark covers the name, and that of an alpha leaves the icon free", null, [() =>
                Tiles().filter(tile => IsOver(tile.querySelector(".alpha-mark"), tile.querySelector(".member-title"))
                    || IsOver(tile.querySelector(".alpha-mark"), tile.querySelector(".member-icon"))
                    || IsOver(tile.querySelector(".element-marks"), tile.querySelector(".member-title")))
                    .map(tile => tile.ariaLabel).join(), ""]);
            await app.Detail("the types lie over the end of the icon, the first one on top", () => {
                Tile("BOSS_NightFox")()?.scrollIntoView({ block: "center" });
            }, [() => {
                const marks = [...Tile("BOSS_NightFox")()?.querySelectorAll(".element-mark") ?? []];
                const [first, second] = marks.map(mark => mark.getBoundingClientRect());
                const icon = Tile("BOSS_NightFox")()?.querySelector(".member-icon") ?? null;

                if (first === undefined || second === undefined) {
                    return "no two marks";
                }

                const top = document.elementFromPoint((second.left + first.right) / 2, (first.top + first.bottom) / 2);
                return [IsOver(marks[0] ?? null, icon), marks[0]?.contains(top),
                    marks.map(mark => mark.getAttribute("title")).join()].join(" ");
            }, "true true Fire,Grass"]);
            await app.Check();
        },
    },
    // A contrast theme takes the backgrounds and the shadows away, which mark a tile without one.
    ...[false, true].map((hasContrast): ITest => ({
        Name: `the eye tells tiles that are on, off and disabled apart${hasContrast ? " in a contrast theme" : ""}`,
        HasOnlyDetails: true,
        ...hasContrast ? { Engines: WithContrast } : {},
        World: { HasContrast: hasContrast },

        /** Compares the looks of tiles. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await app.Step("one tile is off", async () => {
                await app.Click(Tile("Cattiva"));
                await app.Hover(MemberSearch);
            }, [PictureCount, 3]);
            await app.Detail("it looks different", null, [() => TileLook("Nox"), "tick none 1"],
                [() => TileLook("Cattiva").startsWith("no tick grayscale"), true]);
            const tile = Tile("Cattiva")();

            if (tile !== null) {
                tile.disabled = true;
            }

            await app.Detail("a disabled tile is gray", null,
                [() => TileLook("Cattiva").startsWith("no tick grayscale(1)"), true]);
            await app.Step("the keyboard shows its tile with a ring", async () => {
                Tile("Lamball")()?.focus();
                await app.Press("ArrowRight ArrowLeft");
            }, [FocusedTile, "0"]);
            await PressGroup(app, "SpawnPredators");
            await app.Detail("the word for the kind and the symbol for an alpha stay", null,
                [() => Shown(".kind-word, .alpha-mark img", CategoryPart()).length >= 2, true],
                [() => Shown(".kind-word", CategoryPart()).every(word => !hasContrast
                    || getComputedStyle(word).color === getComputedStyle(word.closest(".member-tile") ?? word).color),
                true]);
        },
    })),
    {
        Name: "a filter shows and hides members, and a value keeps its place at each click",

        /** Includes and excludes values. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await ShowFilters(app);
            const night = FilterValue(Words("NocturnalFilterName"));
            const place = JSON.stringify(night()?.getBoundingClientRect());

            for (const [choice, hasNight, hasDay] of [["Included", true, false], ["Excluded", false, true],
                ["No", true, true]] as const) {
                await app.Step(`the choice ${choice}`, () => app.Click(night),
                    [() => night()?.title, Words(`${choice}ChoiceName`, Words("NocturnalFilterName"))],
                    [() => Titles().includes("Nox"), hasNight], [() => Titles().includes("Lamball"), hasDay]);
                await app.Detail("a value keeps its place at a click", null,
                    [() => JSON.stringify(night()?.getBoundingClientRect()), place]);
            }

            await app.Step("an included and an excluded type", async () => {
                await app.Click(FilterValue("Fire"));
                await app.DoubleClick(FilterValue("Grass"));
            }, [() => FilterValue("Grass")()?.dataset.choice, "Excluded"], [Titles, "Foxparks"],
            [ActiveFilters, `${Words("IncludedChoiceName", "Fire")} | ${Words("ExcludedChoiceName", "Grass")}`]);
            await app.Step("each filter with several values has a heading, and one with a lone value has none", null,
                [() => Shown(".filter-values", CategoryPart()).filter(group =>
                    (group.querySelector(".filter-heading") === null)
                    !== (group.querySelectorAll(".filter-value").length === 1)).length, 0],
                [() => Shown(".filter-heading").length > 0, true]);
            await app.Detail("each value has a picture before its word", null,
                [() => Shown("[data-filter=Element] .filter-value img", CategoryPart()).length, 3]);
            await app.Detail("the choices differ by a symbol, not by a color alone", null, [() => new Set(
                ["Fire", "Grass", "Neutral"].map(ChoiceMark)).size, 3]);
            await app.Detail("their texts are readable", () => app.Hover(MemberSearch), [() =>
                Shown(".filter-value, .active-filter", CategoryPart()).filter(button => !IsReadable(button))
                    .map(TextOf).join(), ""]);
            await app.Step("a closed panel leaves the filters", () =>
                ShowFilters(app, false, ByMouse(app)), [Count(".active-filter"), 2]);
            await app.Step("a click removes one", () => app.Click(ActiveFilter(1)),
                [() => Titles().startsWith("Foxparks | Nox"), true],
                [() => document.activeElement === ActiveFilter(0)(), true]);
            await app.Step("the button removes all", () => app.Click(InCategory(".remove-filters")), [Titles, _pals],
                [OpenGroups, GroupNames("SpawnPals")],
                [() => document.activeElement === InCategory(".filter-button")(), true]);
        },
    },
    {
        Name: "the tick box turns all members on or off that the filter shows, and no other",

        /** Filters the members of the night. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await ShowFilters(app);
            await app.Step("no box without a filter", null, [Count(".shown-switch"), 0]);
            await app.Step("the members of the night", () => app.Click(FilterValue(Words("NocturnalFilterName"))),
                [ShownSwitch, `${Words("DeselectShownName", "4")} on`]);
            await app.Step("all go off, in closed groups too", async () => {
                await PressGroup(app, "SpawnAlphas", false);
                await app.Click(InCategory(".shown-switch"));
            }, [ShownSwitch, `${Words("SelectShownName", "4")} off`], [GroupState("SpawnAlphas"), "mixed"]);
            await app.Step("one is on again", () => app.Click(Tile("NightFox")),
                [ShownSwitch, `${Words("SelectShownName", "3")} mixed`]);
            await app.Step("without the filter, the others are on as before", async () => {
                await app.Click(Tile("NightFox"));
                await app.Click(InCategory(".remove-filters"));
            }, [() => Tiles().map(StateOf).join(" "), "on on on off"]);
            await app.Step("tiles that go off stay until another order while only selected ones show", async () => {
                await app.Click(FilterValue(Words("SelectedFilterName")));
                await app.Click(Tile("Cattiva"));
            }, [() => StateOf(Tile("Cattiva")()), "off"], [() => Titles().includes("Cattiva"), true]);
            await app.Step("the other order", () => app.Click(InCategory(".reverse-button")),
                [() => Titles().includes("Cattiva"), false]);
            await app.Step("the box without a match", () => Search(app, "nothing like this"),
                [ShownSwitch, `${Words("SelectShownName", "0")} off disabled`]);
        },
    },
    {
        Name: "the keyboard alone filters the list and clears the filter",

        /** Opens the filters, chooses one and uses the box for all that show. */
        async Run(app) {
            const night = FilterValue(Words("NocturnalFilterName"));
            await OpenList(app);

            // The page gives the focus to the category that opened.
            await Still(Focus);
            await app.Step("Enter opens the filters", async () => {
                InCategory(".filter-button")()?.focus();
                await app.Press("Enter");
            }, [Count(".filter-panel"), 1]);
            await app.Step("Tab reaches a value", () => TabTo(app, night, _mostTabs), [HasRing, true]);

            for (const choice of ["Included", "Excluded", null, "Included"]) {
                await app.Step(`Space: ${choice ?? "no choice"}`, () => app.Press("Space"),
                    [() => night()?.dataset.choice ?? null, choice]);
            }

            await app.Step("the box turns the matches off and keeps the focus", async () => {
                await TabTo(app, InCategory(".shown-switch"), _mostTabs);
                await app.Press("Space");
            }, [() => [...new Set(Tiles().map(StateOf))].join(), "off"],
            [() => document.activeElement === InCategory(".shown-switch")(), true]);
            await app.Step("Enter removes the filters", async () => {
                InCategory(".remove-filters")()?.focus();
                await app.Press("Enter");
            }, [ActiveFilters, ""], [() => document.activeElement === InCategory(".filter-button")(), true]);
        },
    },
    {
        Name: "a removed filter leaves the page at its place and gives the focus to the one beside it",
        World: { Size: [390, 700] },

        /** Removes three filters in a window like that of a phone. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await ShowFilters(app);

            for (const word of ["Neutral", "Fire", "Grass"]) {
                await app.Click(FilterValue(word));
            }

            for (const [removed, left] of [[0, 2], [1, 1], [0, 0]] as const) {
                let place = 0;
                await app.Step(`${String(left)} left`, async () => {
                    ActiveFilter(removed)()?.scrollIntoView({ block: "center" });
                    await Rest();
                    place = Main().scrollTop;
                    await app.Click(ActiveFilter(removed));
                }, [Count(".active-filter"), left], [() => document.activeElement
                    === (left === 0 ? InCategory(".filter-button") : ActiveFilter(0))(), true]);
                const end = Main().scrollHeight - Main().clientHeight;
                await app.Detail("the page stays", null,
                    [() => Math.abs(Main().scrollTop - Math.min(place, end)) <= 1, true]);
            }
        },
    },
    {
        Name: "a click on the button that empties the search leaves the keyboard in the box",

        /** Searches and empties the box. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnHumans");
            await app.Step("a name", () => Search(app, "nox"),
                [OpenGroups, GroupNames("SpawnPals", "SpawnTowerBosses", "SpawnAlphas", "SpawnPredators")]);
            await app.Detail("without a match, the page says so", () => Search(app, "nothing like this"),
                [() => TextOf(CategoryPart()).includes(Words("NoMatchingCharacters")), true]);
            await app.Step("the button empties the box", () => app.Click(ClearSearch), [() => MemberSearch().value, ""],
                [() => document.activeElement === MemberSearch(), true], [OpenGroups, GroupNames("SpawnHumans")]);
        },
    },
    {
        Name: "the area that another setting keeps is gray and says why",
        World: { HasContrast: true },

        /** Looks at the area of Lamball At Start. */
        async Run(app) {
            await OpenList(app, "AreaSelections");
            await PressGroup(app, "RandomizeField");
            const kept = Tile("green_A_SheepBall");
            const reason = Words("KeptAreaText", Words("StartSheepBallSettingName"));
            await app.Step("the tile", null, [() => kept()?.disabled, true], [() => StateOf(kept()), "off"],
                [() => TextOf(kept()?.querySelector(".member-reason")), reason],
                [() => TextOf(document.getElementById(kept()?.getAttribute("aria-describedby") ?? "")), reason],
                [GroupState("RandomizeField"), "on"]);
            await app.Step("a tick tells the areas that are on from this one", null,
                [() => HasTick("green_A_SheepBall"), false], [() => HasTick("1_1_grass_begin"), true]);
            await app.Detail("it looks different from one that is on", null, [() => {
                const other = Found(Tile("1_1_grass_begin"), "the tile 1_1_grass_begin");
                return getComputedStyle(Found(kept, "the kept tile")).color !== getComputedStyle(other).color;
            }, true]);
        },
    },
    {
        Name: "each list keeps its search, its filters, its order and its place while another one shows",
        World: { Size: [1000, 500], Game: "Large" },

        /** Arranges both lists, and looks at them again after another category and another tab. */
        async Run(app) {
            /** What the list shows of what the user did. */
            function ListState(): string {
                return JSON.stringify([OpenGroups(), MemberSearch().value, ActiveFilters(),
                    StateOf(InCategory(".reverse-button")()), Math.round(Main().scrollTop)]);
            }

            /** Arranges the list in its own way. */
            async function Arrange(group: string, value: string): Promise<string> {
                await PressGroup(app, group);
                await app.Click(InCategory(".reverse-button"));
                await ShowFilters(app);
                await app.Click(FilterValue(value));
                await Rest();
                Main().scrollTop = Math.round((Main().scrollHeight - Main().clientHeight) / 2);

                // The tiles that come into view get their own heights, by which the engine moves the page. It tells so
                // a frame later, and only then the app knows the place.
                await Still(ListState);
                return ListState();
            }

            await OpenList(app, "AreaSelections");
            const areas = await Arrange("RandomizeField", "1\u201310");
            await OpenCategory(app, "PossiblePalSpawns");
            const characters = await Arrange("SpawnPals", "2");
            await app.Step("both are scrolled down", null, [() => Main().scrollTop > 500, true]);
            await app.Step("the areas again", () => OpenCategory(app, "AreaSelections"), [ListState, areas]);
            await app.Step("the characters again", () => OpenCategory(app, "PossiblePalSpawns"),
                [ListState, characters]);
            await app.Step("another tab has lists of its own", async () => {
                await OpenTabs(app, 1);
                await OpenList(app);
            }, [ActiveFilters, ""], [OpenGroups, ""]);
            await app.Step("the first tab again", () => app.Click(() => Shown("[role=tab]")[0] ?? null),
                [ListState, characters]);
        },
    },
    {
        Name: "a list as long as that of the game loads the pictures near the view alone",
        World: { Size: [1280, 900], Game: "Large" },

        /** Scrolls through the two groups that are as large as those of the game. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnHumans");
            await PressGroup(app, "SpawnAlphas");
            await app.Step("two large groups", null, [() => Tiles().length > 400, true]);

            // A new search for the tiles at each look would take longer than the app.
            const tiles = Tiles();

            for (const share of [0, 0.5, 1]) {
                /** The tiles within half a page of the view that show no picture. */
                function Empty(): number {
                    return AllInView(tiles, Main().clientHeight / 2).filter(tile => !HasPicture(tile)).length;
                }

                await app.Step(`at ${String(share)} of the page`, () => {
                    Main().scrollTop = (Main().scrollHeight - Main().clientHeight) * share;
                }, [Empty, 0], [() => {
                    const count = tiles.filter(HasPicture).length;
                    return count > 0 && count < 300;
                }, true]);
            }

            await app.Detail("the tiles stand beside each other", () => {
                Main().scrollTop = 0;
            }, [() => Columns() >= 7, true]);
            await app.Detail("also in a narrow window", () => app.Resize(390, 800), [() => Columns() >= 3, true],
                [() => Main().scrollWidth <= Main().clientWidth, true]);
        },
    },
    {
        Name: "the arrow keys and Tab reach each tile and bring it into view, also when a tile is higher than the page",
        World: { Size: [1280, 700], Host: "Windows", Game: "Large" },

        /** Goes through the tiles by each key in a wide window and in the smallest one with large text. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await app.Step("many tiles", null, [() => Tiles().length > 55, true]);

            for (const [size, textSize] of [[[1280, 700], UsualTextSize], [LeastWindow, 32]] as const) {
                await app.Resize(size[0], size[1]);
                await app.SetTextSize(textSize);
                const columns = Columns();

                for (const [key, first, way] of [["ArrowDown", 0, columns], ["ArrowRight", 0, 1],
                    ["ArrowUp", 50, -columns], ["ArrowLeft", 50, -1], ["Tab", 0, 1]] as const) {
                    await app.Step(`the start for ${key} at ${String(size[0])}`, () => {
                        Tiles()[first]?.scrollIntoView({ block: "center" });
                        Tiles()[first]?.focus({ focusVisible: true });
                    });

                    for (let step = 1; step <= 3; step++) {
                        await app.Step(`${key} ${String(step)} at ${String(size[0])}`, () => app.Press(key),
                            [FocusedTile, String(first + step * way)]);
                    }

                    await app.Step(`${key} held at ${String(size[0])}`, () => app.Press(`${key}x2`),
                        [FocusedTile, String(first + 5 * way)]);
                }
            }
        },
    },
    {
        Name: "a tile out of view keeps the focus, also in another language, and still takes a key",
        World: { Game: "Large" },

        /** Scrolls away from the tile. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            const tile = Tiles()[5];
            tile?.focus();
            await app.Step("the wheel", () => app.Scroll(Main, 3_000), [() => Main().scrollTop > 1_000, true]);
            await app.Step("another language", () => {
                document.querySelector(".pop-up-row [lang=de]")?.closest<HTMLElement>(".pop-up-row")?.click();
            }, [() => document.documentElement.lang, "de"], [() => document.activeElement === tile, true]);
            await app.Step("Space", () => app.Press("Space"), [() => StateOf(tile ?? null), "off"]);
        },
    },
    {
        Name: "the page is as high at once as with all tiles laid out",
        HasOnlyDetails: true,
        World: { Game: "Large" },

        /** Compares the heights after another category. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await OpenCategory(app, "AreaSelections");
            await OpenCategory(app, "PossiblePalSpawns");
            await Rest();
            const height = Main().scrollHeight;
            await app.Step("all tiles are laid out", () => {
                const style = new CSSStyleSheet();
                style.replaceSync(".tile-grid, .tile-grid * { content-visibility: visible !important; }");
                document.adoptedStyleSheets.push(style);
                app.Undo(() => {
                    document.adoptedStyleSheets.pop();
                });
            });
            await Rest();
            await app.Detail("the height", null,
                [() => Math.abs(Main().scrollHeight - height) <= 1 || Main().scrollHeight - height, true]);
        },
    },
    {
        Name: "the lists and their filters show all of it in the smallest window, on a phone and in a wide window",
        HasOnlyDetails: true,
        World: { Size: [1280, 800], Host: "Windows" },

        /** Opens each group and the filters in both lists. */
        async Run(app) {
            /** Looks at the list in each window. */
            async function CheckWindows(list: string): Promise<void> {
                for (const [size, textSize] of [[LeastWindow, UsualTextSize], [[390, 844], 32],
                    [[1280, 800], UsualTextSize]] as const) {
                    await app.Resize(size[0], size[1]);
                    await app.SetTextSize(textSize);
                    await app.Detail(`${list} at ${String(size[0])}`, null, [LayoutFaults, ""], [HintFits, true]);
                }
            }

            await OpenList(app);
            await app.Step("the characters", async () => {
                await OpenEachGroup();

                await ShowFilters(app);
                await app.Click(FilterValue(Words("NocturnalFilterName")));
                await app.DoubleClick(() => Shown("[data-filter=Element] .filter-value", CategoryPart())[0] ?? null);
            }, [Count(".active-filter"), 2]);
            await CheckWindows("the characters");
            await app.Check();
            await app.Step("the areas", async () => {
                await OpenCategory(app, "AreaSelections");
                await PressGroup(app, "RandomizeField");
                await ShowFilters(app);
            }, [() => Tiles().length > 0, true]);
            await CheckWindows("the areas");
            await app.ChooseLanguage(MadeUpGerman);
            await app.Detail("the areas in another language", null, [LayoutFaults, ""], [HintFits, true]);
        },
    },
    {
        Name: "the lists show the names of the game in the language of the app",

        /** Chooses the other language and comes back. */
        async Run(app) {
            await OpenList(app);
            await PressGroup(app, "SpawnPals");
            await app.Step("the other language", () => app.ChooseLanguage(MadeUpGerman),
                [Titles, "[Lamball] | [Cattiva] | [Foxparks] | [Nox]"],
                [() => Tiles()[0]?.querySelector("[lang]")?.getAttribute("lang"), "de"]);
            await app.Check();
        },
    },
    {
        Name: "without the game files a note leads to Setup, and the lists take its place without a move",
        World: { Game: null },

        /** Chooses the files while the list waits for them. */
        async Run(app) {
            /** The top of each switch of a group. */
            function Tops(): string {
                return Shown(".member-group .switch", CategoryPart())
                    .map(control => Math.round(control.getBoundingClientRect().top)).join(" ");
            }

            /** The text of the note. */
            function Note(): string {
                return TextOf(Shown(".game-note > p", CategoryPart())[0]);
            }

            await app.Click(Plus);
            await OpenList(app, "AreaSelections");
            await app.Step("the note of the areas", null, [Note, Words("AreasNeedGameText")],
                [Count(".group-button"), 0]);
            await OpenCategory(app, "PossiblePalSpawns");
            await app.Step("the note of the characters", null, [Note, Words("CharactersNeedGameText")],
                [() => Shown(".game-note > p")[0]?.getAttribute("role"), "status"]);
            await app.Step("the messages about the files close", async () => {
                await app.Click(Button("CloseToastButtonName"));
                await app.Click(Button("CloseToastButtonName"));
            }, [Count(".toast"), 0]);
            await app.Step("a group works without its list", () => app.Click(GroupSwitch("SpawnPals")),
                [GroupState("SpawnPals"), "off"]);
            await app.Step("the button opens Setup", () => app.Click(InCategory(".game-note button")),
                [() => Shown(".setup", Page()).length, 1]);
            await app.Step("the user chooses the files", async () => {
                app.Host.GameData.Hold();

                for (const name of ["Archive", "Mappings"]) {
                    app.Host.Dialogs.Plan(app.PathOf(name));
                    await app.Click(() => Need(".framed-button", FileBox(name)));

                    // The host opens one dialog at a time, and refuses the next one until this one has closed.
                    await See(() => NeedAs(HTMLTextAreaElement, "textarea", FileBox(name)).value, app.PathOf(name));
                }
            }, [() => app.Host.Dialogs.Asked.join(), "Choose Archive,Choose Mappings"]);
            await app.Step("the list while the app loads them", async () => {
                await app.Click(() => Shown("[role=tab]").find(tab => TextOf(tab)
                    .startsWith(Words("RandomizerSettingsPageName"))) ?? null);
            }, [Note, Words("GameLoadingText")], [Count(".game-note button"), 0]);
            const tops = Tops();
            await app.Step("the loading ends", async () => {
                for (let told = 0; told < _gameStates; told++) {
                    app.Host.GameData.Next();
                }

                await Rest();
            }, [Count(".game-note"), 0], [() => Shown(".group-button", CategoryPart()).length > 3, true]);
            await app.Detail("the switches of the groups stay at their places", null, [Tops, tops]);
        },
    },
];

/** Whether the hint of the search box fits into it. */
function HintFits(): boolean {
    const box = MemberSearch();
    const copy = box.cloneNode();

    if (!(copy instanceof HTMLInputElement)) {
        return false;
    }

    box.after(copy);
    copy.value = box.placeholder;
    copy.style.fontSize = getComputedStyle(box, "::placeholder").fontSize;
    const fits = copy.value !== "" && copy.scrollWidth <= copy.clientWidth;
    copy.remove();
    return fits;
}