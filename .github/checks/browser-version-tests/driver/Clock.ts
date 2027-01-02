import { MostUnanswered, QuestionMilliseconds }
    from "../../../../PalworldRandomizer.DomRenderer/Browser/WatchAnswers.ts";
import { MillisecondsPerSecond } from "../../../../PalworldRandomizer.DomRenderer/Renderer/MillisecondsPerSecond.ts";
import type { Visit } from "./Visit.ts";

/** The number of frames in which a .NET that runs has long answered a question. */
const _answerFrames = 3;

/** The number of no request. .NET only answers when it is to end the work on it. */
const _noRequest = -1;

/** The time of the page, which HoldTimers keeps from each timer of a second or longer until the test lets it pass. */
export class Clock {
    /** The page. */
    private readonly _visit: Visit;

    /** Takes the page. */
    public constructor(visit: Visit) {
        this._visit = visit;
    }

    /** Lets the seconds pass at once, so use it only while the page asks .NET no questions. */
    public async PassSeconds(seconds: number): Promise<void> {
        await this._visit.Page.evaluate(milliseconds => {
            window.PassTime(milliseconds);
        }, seconds * MillisecondsPerSecond);
    }

    /**
     * Lets the seconds pass from one question of the page to the next, and has .NET answer after each. An answer to a
     * call of the test, which comes after the question, tells that .NET had the time for one.
     */
    public async PassAnswered(seconds: number): Promise<void> {
        await this._visit.Page.evaluate(async ([steps, milliseconds, noRequest]) => {
            const calls = await (window.StartedDotNet ?? Promise.reject(new Error(".NET does not run.")));

            for (let step = 0; step < steps; step++) {
                window.PassTime(milliseconds);
                await calls.Stop(noRequest);
            }
        }, [Math.ceil(seconds * MillisecondsPerSecond / QuestionMilliseconds), QuestionMilliseconds,
            _noRequest] as const);
    }

    /**
     * Lets the time of one question more pass than the page leaves unanswered. The page draws some frames after each,
     * in which a .NET that still runs answers, so that the page does not give up on it.
     */
    public async PassUnanswered(): Promise<void> {
        await this._visit.Page.evaluate(async ([steps, milliseconds, frames]) => {
            for (let step = 0; step < steps; step++) {
                window.PassTime(milliseconds);

                for (let frame = 0; frame < frames; frame++) {
                    await new Promise(requestAnimationFrame);
                }
            }
        }, [MostUnanswered + 1, QuestionMilliseconds, _answerFrames] as const);
    }
}