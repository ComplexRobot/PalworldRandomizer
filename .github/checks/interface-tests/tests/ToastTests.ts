import { Contains, WindowBox } from "../page/Boxes.ts";
import type { ITest } from "../page/ITest.ts";
import { WindowCuts } from "../page/LayoutFaults.ts";
import { Button, Count, Focus, IsAtEnd, Need, Shown } from "../page/Looks.ts";
import { Numbers } from "../page/Numbers.ts";
import { HasText } from "../page/PageFaults.ts";
import { UsualTextSize } from "../page/TestApp.ts";
import { Words } from "../page/Texts.ts";
import { Rest, See } from "../page/Waiting.ts";

/** The most messages that the app shows at once. */
const _mostToasts = 10;

/** How often the wheel turns at most until a part scrolls. */
const _mostTurns = 60;

/** A message of many lines. */
const _longText = "A made-up error with a long text. ".repeat(12);

/** For each message whether the content of the window holds it whole, from the oldest one. */
function WholeToasts(): readonly boolean[] {
    const area = Need(".content").getBoundingClientRect();
    return Shown(".toast").map(toast => Contains(area, toast.getBoundingClientRect()));
}

/** Whether the window shows the title and the X of the newest message. */
function ShowsNewest(): boolean {
    const toast = Shown(".toast").at(-1);
    return [".toast-title", ".close-toast"].every(part =>
        Contains(WindowBox(), toast?.querySelector(part)?.getBoundingClientRect() ?? new DOMRect(-9)));
}

/**
 * The tests of the messages over the page. A test of the logic has no layout, so it cannot show what a message covers,
 * what the pointer hits beside it, and what the wheel scrolls.
 */
export const ToastTests: readonly ITest[] = [
    {
        Name: "each error shows a message over the page, whose X closes it alone",
        World: { Size: [900, 600], HasContrast: true },
        Errors: 2,

        /** Lets the page meet two errors. */
        async Run(app) {
            await app.Step("two errors", () => {
                app.MeetError("The first made-up error.");
                app.MeetError("The second made-up error.");
            }, [Count(".toast"), 2], [() =>
                Shown(".toast").every(toast => HasText(toast, Words("UnhandledErrorTitle"))), true]);
            const area = Need(".content").getBoundingClientRect();
            await app.Step("a reader tells them", null, [() => Shown(".toast")[0]?.getAttribute("role"), "alert"]);
            await app.Detail("they lie over the page", null, [() => Shown(".toast")
                .every(toast => Contains(area, toast.getBoundingClientRect())), true]);
            await app.Step("the whole page marked holds their texts and no button", () => {
                getSelection()?.selectAllChildren(document.body);
            }, [() => String(getSelection()).includes("The second made-up error."), true],
            [() => String(getSelection()).includes(Words("NewTabPageName")), false]);
            await app.Step("the X closes the first one", async () => {
                getSelection()?.removeAllRanges();
                await app.Click(Button("CloseToastButtonName"));
            }, [Count(".toast"), 1], [() => HasText(Need(".toast"), "The second made-up error."), true]);
            await app.Step("the page behind them has the focus", null, [Focus, Words("SearchPagesHint")]);
        },
    },
    {
        Name: "of more messages than fit, the newest shows, the wheel reaches the oldest and nothing is cut",
        Errors: _mostToasts,
        World: { Size: [900, 600] },

        /** Has the page meet many errors. */
        async Run(app) {
            /** Whether the pointer reaches the page beside a message. */
            function LetsThrough(): boolean {
                return getComputedStyle(Need(".toast-stack")).pointerEvents === "none";
            }

            await app.Step("one message leaves the pointer to the page beside it", () => {
                app.MeetError(`${_longText}1`);
            }, [Count(".toast"), 1], [() => WholeToasts().join(), "true"], [LetsThrough, true]);
            await app.Step("many messages", () => {
                Numbers(_mostToasts - 1).forEach(place => {
                    app.MeetError(`${_longText}${String(place + 2)}`);
                });
            }, [Count(".toast"), _mostToasts], [() => WholeToasts().at(-1), true], [() => WholeToasts()[0], false],
            [LetsThrough, false]);
            await app.Step("the wheel goes up to the oldest one", () => app.Scroll(() => Shown(".toast").at(-1) ?? null,
                -20_000), [() => WholeToasts()[0], true]);

            for (const size of [UsualTextSize, 32]) {
                await app.Detail(`a phone with the text size ${String(size)}`, async () => {
                    await app.Resize(360, 640);
                    await app.SetTextSize(size);
                }, [WindowCuts, ""]);
            }
        },
    },
    {
        Name: "the wheel over a message scrolls its text and then a low window",
        World: { Size: [500, 260] },
        Errors: 2,

        /** Turns the wheel over a short message and a long one. */
        async Run(app) {
            const area = Need(".window");

            /** Whether the window scrolled, and to its end. */
            function IsWindowAtEnd(): boolean {
                return area.scrollTop > 0 && IsAtEnd(area);
            }

            /**
             * Turns the wheel over the message until the look is true. An engine keeps the turns that follow each other
             * quickly at the part that the first one scrolled, so the hand goes on for a while.
             */
            async function TurnUntil(look: () => boolean): Promise<void> {
                await app.Hover(() => {
                    const { left, top, width } = Need(".toast").getBoundingClientRect();
                    return { Left: Math.round(left + width / 2), Top: Math.round(Math.max(top, 0) + 12) };
                });

                for (let turned = 0; turned < _mostTurns && !look(); turned++) {
                    await app.Wheel(1_000);
                    await Rest();
                }

                await See(look, true);
            }

            await app.Step("the window scrolls", () => {
                app.MeetError("Short.");
            }, [Count(".toast"), 1], [() => area.scrollHeight > area.clientHeight, true]);
            await app.Step("over a short one", () => TurnUntil(IsWindowAtEnd));
            await app.Step("a message longer than the window", async () => {
                await app.Click(Button("CloseToastButtonName"));
                await app.Resize(400, 200);
                area.scrollTop = 0;
                app.MeetError(_longText);
            }, [Count(".toast"), 1]);
            await app.Step("its end shows", () => TurnUntil(() => {
                const stack = Need(".toast-stack");
                return stack.scrollHeight > stack.clientHeight && stack.scrollTop > 0;
            }));
            await app.Step("then the window scrolls", () => TurnUntil(IsWindowAtEnd));
        },
    },
    {
        Name: "the title and the X of the newest message show in a window that is too low for it",
        World: { Size: [574, 95], Host: "Windows" },
        Errors: 2,

        /** Has the page meet a short and a long error. */
        async Run(app) {
            await app.Step("one message", () => {
                app.MeetError("Short.");
            }, [Count(".toast"), 1], [ShowsNewest, true]);
            await app.Step("a longer one after it", () => {
                app.MeetError(_longText);
            }, [Count(".toast"), 2], [ShowsNewest, true]);
        },
    },
];