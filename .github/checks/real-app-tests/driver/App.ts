import type { IJsonReader } from "./IJsonReader.ts";
import type { InputStep } from "./InputStep.ts";
import type { IPageProbe } from "./IPageProbe.ts";
import type { ISystem } from "./ISystem.ts";
import type { IWindowState } from "./IWindowState.ts";
import { LateError } from "./LateError.ts";
import { Limits } from "./Limits.ts";
import { StateInWords } from "./StateInWords.ts";
import { ChordSteps, TypingSteps } from "./TypedText.ts";

/** The probe, for the functions that run in the page. */
declare const probe: IPageProbe;

/** A point of the screen. */
type ScreenPoint = readonly [number, number];

/** A point of the page. */
type PagePoint = ReturnType<IPageProbe["SpotOf"]>;

/** What a wait in the page ended with: a value, or the last error with what the page showed. */
interface IWaitAnswer<Result> {
    /** The value, missing when the time was over. */
    readonly Value?: Result;

    /** The last error of the look. */
    readonly Failed?: string;

    /** What the page showed. */
    readonly Shown?: unknown;
}

/**
 * An app under test, as a user sees and drives it. Each function that it takes runs in the page and uses nothing from
 * outside but its arguments and the probe.
 */
export class App {
    /** The system under the app. */
    public readonly System: ISystem;

    /** The number of pixels of the screen along a pixel of the page. */
    public Scale = 1;

    /** Drives the app of the system. */
    public constructor(system: ISystem) {
        this.System = system;
    }

    /** The answer of the function in the page. */
    public async Page<Result, Values extends readonly unknown[]>(look: (...values: Values) => Result,
        ...values: Values): Promise<Result> {
        const reader: IJsonReader<Result> = JSON;
        return reader.parse(await this.System.Evaluate(
            `return JSON.stringify((${look.toString()})(...${JSON.stringify(values)})) ?? "null"`));
    }

    /** Waits until the function gives a value in the page, which is not false or an empty text, and gives it. */
    public Until<Result, Values extends readonly unknown[]>(what: string, look: (...values: Values) => Result,
        ...values: Values): Promise<NonNullable<Result>> {
        return this.UntilFor(Limits.Step, what, look, ...values);
    }

    /** Does the same for as many milliseconds as the limit. */
    public async UntilFor<Result, Values extends readonly unknown[]>(limit: number, what: string,
        look: (...values: Values) => Result, ...values: Values): Promise<NonNullable<Result>> {
        const reader: IJsonReader<IWaitAnswer<Result>> = JSON;
        const answer = reader.parse(await this.System.Evaluate(`const look = ${look.toString()};
            return await probe.Until(() => look(...${JSON.stringify(values)}), ${String(limit)})`));

        if (answer.Value === undefined || answer.Value === null) {
            throw new Error(`${what} ${JSON.stringify(values)}: not within ${String(limit)} ms. ${answer.Failed ?? ""} `
                + `The page shows ${JSON.stringify(answer.Shown)}, and the window is ${this.WindowInWords()}`);
        }

        return answer.Value;
    }

    /** Waits until the state of the windows passes the test, and gives the state. */
    public Window(what: string, test: (state: IWindowState) => boolean,
        limit: number = Limits.Step): Promise<IWindowState> {
        const { promise, resolve, reject } = Promise.withResolvers<IWindowState>();

        /** Looks at the state. */
        const look = (): void => {
            if (test(this.System.State)) {
                resolve(this.System.State);
            }
        };
        const stop = this.System.Follow(look);
        const timer = setTimeout(() => {
            reject(new LateError(`${what}: not within ${String(limit)} ms. The window is ${this.WindowInWords()}`));
        }, limit);
        look();
        return promise.finally(() => {
            clearTimeout(timer);
            stop();
        });
    }

    /**
     * The state of the windows once the app took all input so far. On Linux the page can hear of the last move later,
     * for which HeardMove waits.
     */
    public async Settled(): Promise<IWindowState> {
        await this.System.Settle();
        return this.System.State;
    }

    /** Waits until the page is drawn at the scale, and counts with it from then on. */
    public async WaitForScale(scale: number): Promise<void> {
        const { Width: width, Height: height } = this.System.State;
        await this.Until("the page at its scale and its size", (wanted: number, wide: number, high: number) =>
            Math.abs(innerWidth * wanted - wide) <= wanted && Math.abs(innerHeight * wanted - high) <= wanted, scale,
        width, height);
        this.Scale = scale;
    }

    /** Sends the steps of input. */
    public Input(...steps: readonly InputStep[]): Promise<void> {
        return this.System.Input(steps);
    }

    /** Where the point of the page lies on the screen. */
    public OnScreen(point: NonNullable<PagePoint>): ScreenPoint {
        const { Left: left, Top: top } = this.System.State;
        return [Math.round(left + point.Left * this.Scale), Math.round(top + point.Top * this.Scale)];
    }

    /** Waits until the page heard that the pointer moved to the point of the screen, where it was not before. */
    public async HeardMove([left, top]: ScreenPoint): Promise<void> {
        const { Left: windowLeft, Top: windowTop } = this.System.State;
        await this.Until("the last move of the pointer on the page", (wantedLeft: number, wantedTop: number) =>
            probe.Pointer !== null && Math.abs(probe.Pointer.Left - wantedLeft) <= 1
            && Math.abs(probe.Pointer.Top - wantedTop) <= 1, (left - windowLeft) / this.Scale,
        (top - windowTop) / this.Scale);
    }

    /**
     * The middle of the first element of the selector, with the name if one is given, once a click there reaches it.
     */
    public Spot(selector: string, name: string | null = null): Promise<ScreenPoint> {
        return this.SpotFor(`a free ${name ?? "element"}`, (wanted: string, called: string | null) => {
            const found = called === null ? probe.All(wanted)[0] : probe.Named(wanted, called);
            return found === undefined ? null : probe.SpotOf(found);
        }, selector, name);
    }

    /** The middle of the element of the selector at the place among them, once a click there reaches it. */
    public SpotAt(selector: string, place: number): Promise<ScreenPoint> {
        return this.SpotFor(`a free element ${String(place)}`, (wanted: string, index: number) => {
            const found = probe.All(wanted)[index];
            return found === undefined ? null : probe.SpotOf(found);
        }, selector, place);
    }

    /** The middle of the box or the list with the label, once a click there reaches it. */
    public LabeledSpot(label: string): Promise<ScreenPoint> {
        return this.SpotFor("a free control", (called: string) => {
            const found = probe.Labeled(called);
            return found === undefined ? null : probe.SpotOf(found);
        }, label);
    }

    /**
     * Presses the left button at the point, and returns once the page heard the press. A step that follows at once can
     * get lost, because the window manager looks at each press first.
     */
    public async Press(point: ScreenPoint): Promise<void> {
        await this.Page(() => {
            probe.Heard.length = 0;
        });
        await this.Input({ Move: point }, { Down: 1 });
        await this.Until("the press on the page", () => probe.Heard.some(event => event.Type === "mousedown"));
    }

    /** Clicks the point. */
    public async ClickAt(point: ScreenPoint): Promise<void> {
        await this.Press(point);
        await this.Input({ Up: 1 });
    }

    /** Clicks a button that the system handles before the page, which hears only the click. */
    public async ClickWindowButton(name: string): Promise<void> {
        const spot = await this.Spot(".window-button", name);
        await this.Input({ Move: spot });
        await this.Settled();
        await this.Input({ Down: 1 }, { Up: 1 });
    }

    /** Clicks the element of the selector, with the name if one is given. */
    public async Click(selector: string, name: string | null = null): Promise<void> {
        await this.ClickAt(await this.Spot(selector, name));
    }

    /** Clicks the box or the list with the label. */
    public async ClickLabeled(label: string): Promise<void> {
        await this.ClickAt(await this.LabeledSpot(label));
    }

    /** Presses the keys. */
    public Keys(...keys: readonly string[]): Promise<void> {
        return this.Input(...keys.flatMap(key => ChordSteps([], key)));
    }

    /** Presses each key with the key that the shortcuts of the app take. */
    public Shortcut(...keys: readonly string[]): Promise<void> {
        return this.Input(...keys.flatMap(key => ChordSteps([this.System.Modifier], key)));
    }

    /** Types the text on the keyboard. */
    public Type(text: string): Promise<void> {
        return this.Input(...TypingSteps(text));
    }

    /** Waits for the point that the function finds in the page, and gives its place on the screen. */
    private async SpotFor<Values extends readonly unknown[]>(what: string, look: (...values: Values) => PagePoint,
        ...values: Values): Promise<ScreenPoint> {
        return this.OnScreen(await this.Until(what, look, ...values));
    }

    /** The state of the windows as a failure names it. */
    private WindowInWords(): string {
        return StateInWords(this.System.State);
    }
}