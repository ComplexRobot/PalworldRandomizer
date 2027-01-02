import { Shortened } from "../../test-report/Shortened.ts";
import { TestFailure } from "./TestFailure.ts";

/** A step of a test that did not come about. */
export class StepFailure extends TestFailure {
    /** Takes the step, what it had to bring and what the app showed in place of that. */
    public constructor(step: string, expected: unknown, shown: unknown) {
        const [wanted, found] = [expected, shown].map(value => Shortened(JSON.stringify(value ?? null)));
        super(`${step}\n    expected: ${String(wanted)}\n    shown: ${String(found)}`);
        this.name = "StepFailure";
    }
}