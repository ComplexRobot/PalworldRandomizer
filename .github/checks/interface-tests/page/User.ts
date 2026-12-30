import { Distance, type IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";
import type { PageInput } from "../driver/PageInput.ts";
import type { PageRequest } from "../driver/PageRequest.ts";
import { ArrivedInput } from "./ArrivedInput.ts";
import { Hits } from "./Boxes.ts";
import { Numbers } from "./Numbers.ts";
import { Middle } from "./Points.ts";
import type { Shown } from "./Shown.ts";
import type { Target } from "./Target.ts";
import { Frame, Rest, See } from "./Waiting.ts";

/** A button of the mouse. */
type MouseButton = "left" | "middle" | "right" | "back" | "forward";

/** How the user clicks. */
interface IClick {
    /** The button, the left one unless it is given. */
    readonly Button?: MouseButton;

    /** The number of clicks in a row, one unless it is given. */
    readonly Times?: number;
}

/** The target as a text for a failure. */
function Describe(target: Target): string {
    return typeof target === "function" ? target.toString().slice(0, 200) : JSON.stringify(target);
}

/** The number of each button in MouseEvent.buttons. */
const _buttons: ReadonlyMap<MouseButton, number> = new Map([["left", 1], ["right", 2], ["middle", 4], ["back", 8],
    ["forward", 16]]);

/** The number of each modifier key in the DevTools protocol. */
const _modifiers: Readonly<Record<string, number>> = { Alt: 1, Control: 2, Meta: 4, Shift: 8 };

/** The steps in which the hand reaches a place. */
const _steps = 3;

/** The element or the place that the target gives now. */
function Find(target: Target): Element | IPoint | null {
    return typeof target === "function" ? target() : target;
}

/** The start of the markup of the element, for the text of a failure. */
function Markup(element: Element | null): string {
    return element?.outerHTML.slice(0, 120) ?? "nothing";
}

/**
 * The hands of the user. Each gesture travels to the engine as a whole and comes back as events of the engine. No
 * gesture happens twice.
 */
export class User {
    /** The inputs that arrived. */
    protected readonly Arrived = new ArrivedInput();

    /** Where the pointer is. */
    private _at: IPoint = { Left: 0, Top: 0 };

    /** The buttons that are down, as MouseEvent.buttons counts them. */
    private _held = 0;

    /** The modifier keys that are down. */
    private _keys = 0;

    /** Whether the pointer is a pen. */
    private _isPen = false;

    /** Moves the pointer to the target. */
    async Hover(target: Target): Promise<void> {
        const place = await this.Reach(target);
        await this.Send([this.Move(place)]);
    }

    /** Clicks the target. */
    async Click(target: Target, { Button: button = "left", Times: times = 1 }: IClick = {}): Promise<void> {
        const place = await this.Reach(target);
        const clicks = Numbers(times).flatMap(index =>
            [this.PressButton(place, button, index + 1), this.ReleaseButton(place, button, index + 1)]);

        await this.Send([this.Move(place), ...clicks]);
    }

    /** Clicks a control that is switched off. An engine tells the page nothing of such a click. */
    async ClickDead(target: Target): Promise<void> {
        const place = await this.Reach(target);
        await this.Send([this.Move(place)]);
        await this.Ask({
            Kind: "Gesture",
            Inputs: [this.PressButton(place, "left", 1), this.ReleaseButton(place, "left", 1)],
        });
        await this.Send([this.Move({ Left: place.Left, Top: Math.max(place.Top - 60, 0) })]);
    }

    /** Presses the target by a script, for the way to the start of a test that other tests go by the mouse. */
    async Jump(target: () => HTMLElement | null): Promise<void> {
        await See(() => target() !== null, true);
        target()?.click();
    }

    /** Clicks the target twice in a row. */
    DoubleClick(target: Target): Promise<void> {
        return this.Click(target, { Times: 2 });
    }

    /** Clicks the target with the right button, which opens a menu. */
    OpenMenu(target: Target): Promise<void> {
        return this.Click(target, { Button: "right" });
    }

    /** Presses the left button on the target and keeps it down on the way over the places. */
    async Grab(target: Target, ...way: readonly Target[]): Promise<void> {
        const place = await this.Reach(target);
        await this.Send([this.Move(place), this.PressButton(place, "left", 1), ...this.Way(way)]);
    }

    /** Moves on to the target with whatever is held. */
    async Pull(...way: readonly Target[]): Promise<void> {
        await this.Send(this.Way(way));
    }

    /** Releases the left button. */
    async Drop(): Promise<void> {
        await this.Send([this.ReleaseButton(this._at, "left", 1)]);
    }

    /** Drags the target over the places and releases it in the same moment as the last move. */
    async Drag(target: Target, ...way: readonly Target[]): Promise<void> {
        const place = await this.Reach(target);
        await this.Send([this.Move(place), this.PressButton(place, "left", 1), ...this.Way(way),
            this.ReleaseButton(this._at, "left", 1)]);
    }

    /** Takes a pen in the place of the mouse until the test ends. Only Chromium has one. */
    TakePen(): void {
        this._isPen = true;
    }

    /** Turns the wheel over the target. */
    async Scroll(target: Target, down: number): Promise<void> {
        await this.Hover(target);
        await this.Wheel(down);
    }

    /** Turns the wheel where the pointer is. */
    async Wheel(down: number): Promise<void> {
        await this.Send([{ Kind: "Wheel", ...this._at, Down: down }]);
    }

    /** Touches the target with a finger for a moment. */
    async Tap(target: Target): Promise<void> {
        const place = await this.Reach(target);
        await this.Send([{ Kind: "Tap", ...place, IsSecond: false }]);
    }

    /**
     * Taps the target twice in a row, the second time once the look shows what the first tap does. When that takes the
     * element away from under a finger, the page never gets the end of the touch.
     */
    async DoubleTap(target: Target, look: () => Shown, wanted: Shown): Promise<void> {
        const place = await this.Reach(target);
        await this.Send([{ Kind: "Tap", ...place, IsSecond: false }]);
        await See(look, wanted);
        await this.Send([{ Kind: "Tap", ...place, IsSecond: true }]);
    }

    /** Drags a finger from the target over the places. Only Chromium has a finger that moves. */
    async Swipe(target: Target, ...way: readonly Target[]): Promise<void> {
        await this.Touch(target, ...way);
        await this.LiftFinger();
    }

    /** Takes the finger off the screen. */
    async LiftFinger(): Promise<void> {
        await Rest();
        await this.Send([{ Kind: "FingerUp", Left: this._at.Left, Top: this._at.Top }]);
    }

    /**
     * Moves the finger on over the places. Waits for none of the moves, since an engine that scrolls by them keeps them
     * from the page.
     */
    async PullFinger(...way: readonly Target[]): Promise<void> {
        for (const input of this.FingerWay(way)) {
            await Rest();
            await this.Ask({ Kind: "Gesture", Inputs: [input] });
        }
    }

    /**
     * Puts a finger on the target and moves it over the places, where it stays. Like a real finger, it leaves the page
     * two frames before each touch. Chromium learns in them whether the element lets a finger scroll. When the moves
     * came at once, it guessed, and took a drag for a scroll or a scroll for a drag in 1 of 18 rounds.
     */
    async Touch(target: Target, ...way: readonly Target[]): Promise<void> {
        const place = await this.Reach(target);
        this._at = place;
        await Rest();
        await this.Send([{ Kind: "FingerDown", ...place }]);

        for (const input of this.FingerWay(way)) {
            await Rest();
            await this.Send([input]);
        }
    }

    /**
     * Presses the keys one after the other, such as "Control+KeyT Tab". A number after a key, as in Tabx3, is the
     * number of presses that the page gets while the key is held.
     */
    async Press(chords: string): Promise<void> {
        await this.Send(chords.split(" ").flatMap(chord => {
            const [, names = "", count = "1"] = /^(.+?)(?:x(\d+))?$/.exec(chord) ?? [];
            const keys = names.split("+");
            const last = keys.pop() ?? "";
            return [...keys.map(key => this.KeyDown(key)),
                ...Array.from({ length: Number(count) }, () => this.KeyDown(last)), this.KeyUp(last),
                ...keys.reverse().map(key => this.KeyUp(key))];
        }));
    }

    /** Types the text key by key. */
    async Type(text: string): Promise<void> {
        await this.Send(Array.from(text).flatMap(key => [this.KeyDown(key), this.KeyUp(key)]));
    }

    /** Puts the text in at once, as an input method for other letters does. */
    async Put(text: string): Promise<void> {
        await this.Send([{ Kind: "Text", Text: text }]);
    }

    /** Gives the window another size, as the user does at its edge. */
    async Resize(width: number, height: number): Promise<void> {
        if (innerWidth !== width || innerHeight !== height) {
            await this.Ask({ Kind: "Size", Width: width, Height: height });
            await See(() => `${String(innerWidth)} ${String(innerHeight)}`, `${String(width)} ${String(height)}`);
        }

        await Rest();
    }

    /** The place that lies the pixels away from the pointer. */
    By(across: number, down: number): IPoint {
        return { Left: this._at.Left + across, Top: this._at.Top + down };
    }

    /** Forgets what is held, as a new page does. */
    protected LetAllGo(): void {
        this._held = 0;
        this._keys = 0;
        this._isPen = false;
        this.Arrived.Clear();
    }

    /** Asks the driver outside of the page. */
    protected Ask(request: PageRequest): Promise<unknown> {
        return window.AskDriver(request);
    }

    /** Sends the inputs together and settles once they arrived. */
    private async Send(inputs: readonly PageInput[]): Promise<void> {
        await this.Arrived.Await(inputs, () => this.Ask({ Kind: "Gesture", Inputs: inputs }));
    }

    /** The place of the target, to which the page scrolls as far as it must. Fails when something covers it. */
    private async Reach(target: Target): Promise<IPoint> {
        await See(() => Find(target) === null ? `no ${Describe(target)}` : "found", "found");
        const found = Find(target);

        if (!(found instanceof Element)) {
            return found ?? this._at;
        }

        if (!Hits(found, Middle(found))) {
            found.scrollIntoView({ block: "center", inline: "center", behavior: "instant" });
            await Frame();
        }

        const place = Middle(found);

        if (!Hits(found, place)) {
            const cover = document.elementFromPoint(place.Left, place.Top);
            throw new Error(`${Markup(cover)} covers ${Markup(found)} at ${JSON.stringify(place)}`);
        }

        return place;
    }

    /** The moves over the places, each in some steps as a hand makes them. */
    private Way(way: readonly Target[]): readonly (PageInput & IPoint)[] {
        return way.flatMap(target => {
            const found = Find(target);
            const end = found instanceof Element ? Middle(found) : found ?? this._at;
            const start = this._at;
            return Numbers(_steps).map(index => this.Move({
                Left: Math.round(start.Left + (end.Left - start.Left) * (index + 1) / _steps),
                Top: Math.round(start.Top + (end.Top - start.Top) * (index + 1) / _steps),
            }));
        });
    }

    /** The moves of a finger over the places. A finger that stays where it is makes no event. */
    private FingerWay(way: readonly Target[]): readonly PageInput[] {
        const start = this._at;
        const moves = this.Way(way);
        return moves.filter((move, index) => Distance(move, moves[index - 1] ?? start) > 0)
            .map(({ Left: left, Top: top }) => ({ Kind: "FingerMove", Left: left, Top: top }));
    }

    /** The move to the place. */
    private Move(place: IPoint): PageInput & IPoint {
        this._at = place;
        return this.Pointer("Move", place, null, 0);
    }

    /** The press of the button. */
    private PressButton(place: IPoint, button: MouseButton, clicks: number): PageInput & IPoint {
        this._held |= _buttons.get(button) ?? 0;
        return this.Pointer("Press", place, button, clicks);
    }

    /** The release of the button. */
    private ReleaseButton(place: IPoint, button: MouseButton, clicks: number): PageInput & IPoint {
        this._held &= ~(_buttons.get(button) ?? 0);
        return this.Pointer("Release", place, button, clicks);
    }

    /** An input of the mouse or the pen at the place. */
    private Pointer(kind: "Move" | "Press" | "Release", place: IPoint, button: MouseButton | null,
        clicks: number): PageInput & IPoint {
        return {
            Kind: kind, Left: place.Left, Top: place.Top, Button: button, Held: this._held, Clicks: clicks,
            Modifiers: this._keys, IsPen: this._isPen,
        };
    }

    /** The press of the key. */
    private KeyDown(key: string): PageInput {
        this._keys |= _modifiers[key] ?? 0;
        return { Kind: "KeyDown", Key: key };
    }

    /** The release of the key. */
    private KeyUp(key: string): PageInput {
        this._keys &= ~(_modifiers[key] ?? 0);
        return { Kind: "KeyUp", Key: key };
    }
}