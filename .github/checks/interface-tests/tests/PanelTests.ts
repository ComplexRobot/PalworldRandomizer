import type { Edge } from "../../../../PalworldRandomizer.DomRenderer/UI/Docking/Edge.ts";
import { Contains, IsNear, IsSameBox, WindowBox } from "../page/Boxes.ts";
import { FingerFaults } from "../page/FingerFaults.ts";
import type { ITest } from "../page/ITest.ts";
import { LeastWindow } from "../page/LeastWindow.ts";
import {
    Count, Focus, HasRing, Named, Need, PageButton, Parts, Plus, Row, Rows, Shown, Strip,
} from "../page/Looks.ts";
import {
    BorderAfter, BoxIn, BoxOf, CheckContents, CutStrips, Fill, Handle, HideButton, MoveButton, Part, PartsBox, PlaceRow,
    Scrollers, Stands, StripOf, Strips, Use,
} from "../page/PagePanels.ts";
import type { TestApp } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest, Stays } from "../page/Waiting.ts";

/** The highlighted area of a drag. */
const _area = ".drop-area";

/** The places of the menu for the results on the page with two panels, in their order. */
const _places: readonly (readonly [Edge, string | null])[] = [
    ["Left", null], ["Right", null], ["Top", null], ["Bottom", null], ["Left", "GenerationStatus"],
    ["Right", "GenerationStatus"], ["Bottom", "GenerationStatus"], ["Left", "Main"], ["Right", "Main"],
];

/** Opens the page with two panels, and puts something into each part that the user can type and scroll. */
async function OpenPage(app: TestApp): Promise<void> {
    await app.Step("the page with two panels opens", () => app.Jump(PageButton("RandomizerGenerate")),
        [() => Scrollers().length, 3]);
    Fill(Scrollers());
    await Use(Scrollers());
}

/** The place in the part, as shares of its width and height. */
function In(name: string, across: number, down: number): () => { readonly Left: number; readonly Top: number } {
    return () => {
        const { left, top, width, height } = BoxOf(name);
        return { Left: Math.round(left + width * across), Top: Math.round(top + height * down) };
    };
}

/** Goes to the row of the open menu with the Down key and picks it. */
async function PickByKeys(app: TestApp, edge: Edge, neighbor: string | null): Promise<void> {
    const rows = Shown(".pop-up .pop-up-row");
    const row = PlaceRow(edge, neighbor)();
    const steps = rows.findIndex(one => one === row) - rows.findIndex(one => one === document.activeElement);
    await app.Press(`${steps === 0 ? "" : `ArrowDownx${String((steps + rows.length) % rows.length)} `}Enter`);
}

/**
 * The tests of the panels of a page. A test of the logic has no layout and gets no drag of an engine, so it cannot show
 * where a panel lands, and what its parts keep while it moves.
 */
export const PanelTests: readonly ITest[] = [
    {
        Name: "a panel that the mouse drags lands where the area showed, and each part keeps what the user did",
        World: { Size: [1600, 900] },

        /** Drags the results to three places. */
        async Run(app) {
            await OpenPage(app);

            for (const [edge, neighbor, target] of [["Left", "Main", In("Main", 0.15, 0.5)],
                ["Bottom", null, () => ({ Left: 800, Top: Math.round(PartsBox().bottom) - 8 })],
                ["Right", "GenerationStatus", In("GenerationStatus", 0.85, 0.5)]] as const) {
                const before = BoxOf("Results");
                await app.Step(`the area ${edge} of ${neighbor ?? "the page"}`, () =>
                    app.Grab(Handle("Results"), target), [Count(_area), 1],
                [() => IsSameBox(before, BoxOf("Results")), true]);
                const area = Need(_area).getBoundingClientRect();
                await app.Step("the release", () => app.Drop(), [Count(_area), 0],
                    [() => Stands("Results", edge, neighbor), true]);
                await app.Detail("it lies where the area showed", null,
                    [() => IsSameBox(area, BoxOf("Results")), true]);
                await CheckContents(app);
            }
        },
    },
    {
        Name: "a panel stays after Escape, after a release elsewhere and after a click on its header",
        World: { HasContrast: true, TextSize: 20, Size: [1500, 900] },

        /** Ends drags of the results without a move. */
        async Run(app) {
            await OpenPage(app);
            const before = Parts();
            BoxIn(1)()?.focus();
            await app.Step("the area", () => app.Grab(Handle("Results"), In("Main", 0.5, 0.9)), [Count(_area), 1]);
            await app.Detail("it has a line in a contrast theme", null,
                [() => Number.parseFloat(getComputedStyle(Need(_area)).borderTopWidth) >= 2, true]);
            await app.Step("Escape", () => app.Press("Escape"), [Count(_area), 0]);
            await app.Drop();
            await Stays(Parts, before);
            await app.Step("the area shows again", () => app.Grab(Handle("Results"), In("Main", 0.5, 0.9)),
                [Count(_area), 1]);
            await app.Step("a release over the tabs", () => app.Pull(Plus), [Count(_area), 0]);
            await app.Drop();
            await Stays(Parts, before);
            await app.Click(Handle("Results"));
            await Stays(Parts, before);
            await app.Step("the focus stays", null, [Focus, "Text 1"], [Strip, "1*"]);
            await CheckContents(app);
        },
    },
    {
        Name: "the menu of a panel moves it to each place by the keyboard alone",
        World: { Size: [1600, 900], Language: "de" },

        /** Goes through the rows of the menu. */
        async Run(app) {
            await OpenPage(app);
            await app.Step("the menu marks the present place", async () => {
                MoveButton("Results")()?.focus();
                await app.Press("Enter");
            }, [Focus, Words("RightEdgeRowName")], [Rows, _places.map(([edge, neighbor]) => {
                const name = neighbor === "Main" ? Words("MainPartName") : Words("GenerationStatusPanelName");
                const text = neighbor === null ? Words(`${edge}EdgeRowName`) : Words(`${edge}SideRowName`, name);
                return `${edge === "Right" && neighbor === null ? "*" : ""}${text}`;
            }).join(" | ")]);
            await app.Press("Escape");

            for (const [edge, neighbor] of _places) {
                await app.Step(`${edge} of ${neighbor ?? "the page"}`, async () => {
                    await app.Press("Enter");
                    await PickByKeys(app, edge, neighbor);
                }, [() => Stands("Results", edge, neighbor), true], [Count(".pop-up"), 0],
                [() => document.activeElement === MoveButton("Results")(), true]);
            }

            await CheckContents(app);
        },
    },
    {
        Name: "a finger moves a panel by its header and by its menu",
        HasTouch: true,
        Engines: ["chromium"],
        World: { Size: [1600, 900] },

        /** Drags the results with a finger and taps the rows of their menu. */
        async Run(app) {
            await app.Step("the page", () => app.Tap(PageButton("RandomizerGenerate")), [() => Scrollers().length, 3]);
            await app.Step("a drag to the left edge", () => app.Swipe(Handle("Results"), () => ({
                Left: Math.round(PartsBox().left) + 8, Top: Math.round(PartsBox().top + PartsBox().height / 2),
            })), [() => Stands("Results", "Left", null), true], [Count(_area), 0]);
            await app.Step("the menu", () => app.Tap(MoveButton("Results")), [Count(".pop-up"), 1]);
            await app.Step("a tap on a row", () => app.Tap(PlaceRow("Right", "Main")),
                [() => Stands("Results", "Right", "Main"), true]);
        },
    },
    {
        Name: "a panel hides to a strip and opens again, with the mouse and with the keyboard",

        /** Hides both panels and opens them, and follows the focus and the contents. */
        async Run(app) {
            await OpenPage(app);
            const open = Parts();
            BoxIn(0)()?.focus({ preventScroll: true });
            const names = [...Scrollers()].map(part => part.closest("[data-part]")?.getAttribute("data-part"));
            await app.Step("the first part is the panel above", null, [() => names.join(" "),
                "GenerationStatus Main Results"]);
            await app.Step("a click hides the panel above", () => app.Click(HideButton("GenerationStatus")),
                [Strips, "GenerationStatus"], [Focus, Words("GenerationStatusPanelName")],
                [() => Stands("GenerationStatus", "Top", "Main"), true],
                [() => IsNear(BoxOf("GenerationStatus").height, 32), true]);
            await app.Step("a click hides the other one", () => app.Click(HideButton("Results")),
                [Strips, "GenerationStatus Results"], [Focus, Words("ResultsPanelName")],
                [() => IsNear(BoxOf("Results").width, 32), true], [() => Stands("Results", "Right", null), true]);
            await app.Step("a click opens it, and its button has the focus", () => app.Click(StripOf("Results")),
                [Strips, "GenerationStatus"], [Focus, Words("HidePanelButtonName", Words("ResultsPanelName"))]);
            await app.Step("a click opens the other one, whose text box gets the focus back", () =>
                app.Click(StripOf("GenerationStatus")), [Parts, open], [Focus, "Text 0"]);
            await CheckContents(app);
            await app.Step("Shift+Tab goes to the button that hides it", async () => {
                await app.Press("Shift+Tab");

                // Firefox also stops at a part that scrolls.
                if (document.activeElement?.matches(".panel-body") === true) {
                    await app.Press("Shift+Tab");
                }
            }, [Focus, Words("HidePanelButtonName", Words("GenerationStatusPanelName"))], [HasRing, true]);
            await app.Step("Enter hides it", () => app.Press("Enter"), [Strips, "GenerationStatus"],
                [Focus, Words("GenerationStatusPanelName")]);
            await app.Step("Tab goes on into the main part and back", () => app.Press("Tab Shift+Tab"),
                [Focus, Words("GenerationStatusPanelName")], [HasRing, true]);
            await app.Step("Space opens it", () => app.Press("Space"), [Parts, open],
                [() => Scrollers()[0]?.contains(document.activeElement), true]);
            await app.Step("Tab reaches the end of the panel, which scrolls there", async () => {
                BoxIn(0)()?.focus({ preventScroll: true });
                await app.Press("Tab");
            }, [Focus, "End 0"], [() => (Scrollers()[0]?.scrollTop ?? 0) > 1_000, true]);
        },
    },
    {
        Name: "in the smallest window the panels are strips that open over the page",
        World: {
            Size: LeastWindow, TextSize: 32, HasContrast: true, Host: "Windows",
        },

        /** Opens each panel over the page, moves one and lets the window grow. */
        async Run(app) {
            await OpenPage(app);
            await app.Step("both panels are strips", null, [Strips, "GenerationStatus Results"]);
            await app.Detail("their titles", null, [CutStrips, ""]);

            for (const name of ["GenerationStatus", "Results"]) {
                await app.Step(`${name} opens over the page`, () => app.Click(StripOf(name)),
                    [() => Shown(".docked-panel").length, 1], [() => Shown(".docked-part").length, 0]);
                await app.Check();
                await app.Step(`${name} hides again`, () => app.Click(HideButton(name)),
                    [Strips, "GenerationStatus Results"], [() => Shown(".docked-part").length, 1]);
            }

            await app.Step("a drag of a strip moves nothing", () => app.Grab(StripOf("Results"), () => ({
                Left: Math.round(PartsBox().left) + 8, Top: app.By(0, 0).Top,
            })), [Count(_area), 0]);
            await app.Drop();
            await Stays(Strips, "GenerationStatus Results");
            await app.Step("the menu of the open panel", async () => {
                await app.Press("Tab");
                StripOf("Results")()?.focus();
                await app.Press("Enter");
                await app.Click(MoveButton("Results"));
            }, [Count(".pop-up"), 1], [() => FingerFaults(".pop-up"), ""]);
            await app.Detail("it fits", null,
                [() => Contains(WindowBox(), Need(".pop-up").getBoundingClientRect()), true]);
            await app.Step("a pick keeps it open", () => app.Click(PlaceRow("Left", null)), [Count(".pop-up"), 0],
                [Strips, "GenerationStatus"]);
            await app.Step("its strip stands at the new place", () => app.Click(HideButton("Results")),
                [() => Stands("Results", "Left", null), true]);
            await app.Step("a large window opens both", () => app.Resize(1900, 1000), [Strips, ""],
                [() => Stands("Results", "Left", null), true]);
        },
    },
    {
        Name: "a panel dragged in a small window leaves its strip where the area was",
        World: { Size: [420, 500] },

        /** Drags the open results to the left edge. */
        async Run(app) {
            await OpenPage(app);
            await app.Step("the panel opens", () => app.Click(StripOf("Results")), [Strips, "GenerationStatus"]);
            await app.Step("the area at the left edge", () => app.Grab(Handle("Results"), () => ({
                Left: Math.round(PartsBox().left) + 8, Top: Math.round(PartsBox().top + PartsBox().height / 2),
            })), [Count(_area), 1]);
            const area = Need(_area).getBoundingClientRect();
            await app.Step("the release", () => app.Drop(), [Strips, "GenerationStatus Results"],
                [Focus, Words("ResultsPanelName")]);
            await app.Detail("the strip lies where the area was", null,
                [() => IsSameBox(area, BoxOf("Results")), true]);
        },
    },
    {
        Name: "the strips of two hidden panels show their whole titles in each arrangement",
        World: { Size: [1500, 900] },

        /** Puts the panels one above the other, side by side and around the main part, and hides them. */
        async Run(app) {
            await OpenPage(app);

            /** Moves the panel by its menu. */
            async function Move(name: string, edge: Edge, neighbor: string | null): Promise<void> {
                await app.Jump(MoveButton(name));
                await app.Jump(PlaceRow(edge, neighbor));
            }

            const layouts = [
                [() => Move("GenerationStatus", "Top", "Results"), "Right", "Right"],
                [async () => {
                    await Move("GenerationStatus", "Top", null);
                    await Move("Results", "Right", "GenerationStatus");
                }, "Top", "Top"],
                [async () => {
                    await Move("Results", "Bottom", null);
                    await Move("GenerationStatus", "Left", "Main");
                }, "Left", "Bottom"],
            ] as const;

            for (const [arrange, status, results] of layouts) {
                await app.Step(`the panels at ${status} and ${results}`, arrange, [Strips, ""], [Count(".pop-up"), 0]);
                await app.Step("both hide", async () => {
                    await app.Click(HideButton("GenerationStatus"));
                    await app.Click(HideButton("Results"));
                }, [Strips, "GenerationStatus Results"]);
                await app.Detail("each strip takes the whole side and shows its title", null, [CutStrips, ""],
                    [() => [["GenerationStatus", status], ["Results", results]].every(([name = "", edge]) => {
                        const { width, height } = BoxOf(name);
                        return edge === "Left" || edge === "Right" ? IsNear(width, 32) && height > 300
                            : IsNear(height, 32) && width > 300;
                    }), true]);
                await app.Step("also in a small window", () => app.Resize(420, 420),
                    [Strips, "GenerationStatus Results"]);
                await app.Detail("their titles in a small window", null, [CutStrips, ""]);
                await app.Step("and in a large one again", async () => {
                    await app.Resize(1500, 900);
                    await app.Click(StripOf("GenerationStatus"));
                    await app.Click(StripOf("Results"));
                }, [Strips, ""]);
            }
        },
    },
    {
        Name: "a moved panel has a border beside its new neighbor and keeps its size at the next move",
        World: { Size: [1600, 900] },

        /** Moves the results, drags their border and moves them again. */
        async Run(app) {
            await OpenPage(app);
            await app.Step("left of the main part", () => app.Drag(Handle("Results"), In("Main", 0.15, 0.5)),
                [() => Stands("Results", "Left", "Main"), true]);
            const { width } = BoxOf("Results");
            await app.Step("the border there makes the panel wider", () =>
                app.Drag(BorderAfter("Results"), () => app.By(100, 0)),
            [() => Math.round(BoxOf("Results").width - width), 100], [() => Stands("Results", "Left", "Main"), true]);
            const wide = BoxOf("Results").width + Need(".docked-border").getBoundingClientRect().height;
            await app.Step("it keeps the size on the other side", () =>
                app.Drag(Handle("Results"), In("Main", 0.85, 0.5)), [() => Stands("Results", "Right", "Main"), true],
            [() => IsNear(BoxOf("Results").width, wide), true]);
            await app.Step("the menu puts it at the bottom", async () => {
                await app.Click(MoveButton("Results"));
                await app.Click(PlaceRow("Bottom", null));
            }, [() => Stands("Results", "Bottom", null), true]);
            const { height } = BoxOf("Results");
            await app.Step("a key moves the border there", async () => {
                BorderAfter("Main")()?.focus();
                await app.Press("ArrowUp");
            }, [() => Math.round(BoxOf("Results").height - height), 16]);
        },
    },
    {
        Name: "each part is at its end again after it grew and shrank back",

        /** Scrolls the parts to their ends, and hides and moves what lies beside them. */
        async Run(app) {
            await OpenPage(app);
            Scrollers().forEach(part => {
                part.style.overflowAnchor = "none";
                part.scrollTop = part.scrollHeight;
            });
            await Rest();

            /** How far each part scrolled down, in steps of two pixels. */
            function Places(): string {
                return Scrollers().map(part => Math.round(part.scrollTop / 2)).join(" ");
            }

            const before = Places();
            await app.Step("the panel above hides", () => app.Click(HideButton("GenerationStatus")),
                [Strips, "GenerationStatus"], [() => Places() === before, false]);
            await Rest();
            await app.Step("and opens", () => app.Click(StripOf("GenerationStatus")), [Places, before]);
            BorderAfter("GenerationStatus")()?.focus();
            await app.Step("its border goes down", () => app.Press("ArrowDown"), [() => Places() === before, false]);
            await Rest();
            await app.Step("and back", () => app.Press("ArrowUp"), [Places, before]);
        },
    },
    {
        Name: "the menu of a panel at the bottom opens above its button with all rows in view",

        /** Opens the menu at the bottom, and again right after it was open elsewhere. */
        async Run(app) {
            await OpenPage(app);

            /** Whether the menu shows whole in the window. */
            function IsWhole(): boolean {
                const menu = Need(".pop-up");
                return Contains(WindowBox(), menu.getBoundingClientRect()) && menu.scrollHeight <= menu.clientHeight;
            }

            await app.Step("the results go to the bottom", async () => {
                await app.Click(MoveButton("Results"));
                await app.Click(PlaceRow("Bottom", null));
            }, [() => Stands("Results", "Bottom", null), true]);
            await app.Step("the menu there", () => app.Click(MoveButton("Results")), [Count(".pop-up"), 1],
                [() => FingerFaults(".pop-up"), ""]);
            await app.Detail("it lies above its button with all rows", null, [IsWhole, true],
                [() => Need(".pop-up").getBoundingClientRect().bottom
                    <= (MoveButton("Results")()?.getBoundingClientRect().top ?? 0) + 1, true]);
            await app.Step("a pick to the right and back at once", async () => {
                await app.Click(PlaceRow("Right", null));
                await app.Click(MoveButton("Results"));
                PlaceRow("Bottom", null)()?.click();
                await Promise.resolve();
                MoveButton("Results")()?.click();
            }, [() => Stands("Results", "Bottom", null), true], [Count(".pop-up"), 1],
            [() => FingerFaults(".pop-up"), ""]);
            await app.Detail("it has all rows again", null, [IsWhole, true]);
            await app.Press("Escape");
            app.LeaveOutPositionArea();
            await app.Step("the menu in a web view without position-area", () => app.Click(MoveButton("Results")),
                [Count(".pop-up"), 1], [() => FingerFaults(".pop-up"), ""]);
            await app.Detail("it has all rows there too", null, [IsWhole, true]);
        },
    },
    {
        Name: "each page with panels opens with them at their places",

        /** Opens each page of the New Tab page. */
        async Run(app) {
            for (const [page, places] of [["RandomizerSettings", ["Categories"]], ["SpawnEditor", ["SpawnAreas"]],
                ["Settings", ["Categories"]]] as const) {
                await app.Step(`the page ${page}`, async () => {
                    await app.Click(Plus);
                    await app.Click(PageButton(page));
                }, [() => places.every(name => Part(name).matches(".docked-panel")), true], [Strips, ""],
                [() => Stands(places[0], "Left", null), true]);
            }

            await app.Step("none of them has a row twice", () => app.Click(MoveButton("Categories")),
                [Count(".pop-up"), 1], [() => Row(Words("LeftEdgeRowName"))()?.getAttribute("aria-checked"), "true"]);
            await app.Step("Escape gives the focus back to the button", () => app.Press("Escape"),
                [() => document.activeElement === Named(Words("MovePanelButtonName", Words("CategoriesPanelName")))(),
                    true]);
        },
    },
];