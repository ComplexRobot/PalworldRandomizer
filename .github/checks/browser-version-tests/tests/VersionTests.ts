import type { IVersionTest } from "../driver/IVersionTest.ts";
import { CallTests } from "./CallTests.ts";
import { DotNetEndTests } from "./DotNetEndTests.ts";
import { FailedStartTests } from "./FailedStartTests.ts";
import { FileTests } from "./FileTests.ts";
import { FirstVisitTests } from "./FirstVisitTests.ts";
import { GameDataTests } from "./GameDataTests.ts";
import { IsolationTests } from "./IsolationTests.ts";
import { StorageTests } from "./StorageTests.ts";

/**
 * Every test of the browser version, in the order in which they start. The files with the longest tests come first, so
 * that no page still works on one of these when the others are done. Each file says why a test of the logic cannot show
 * its faults.
 */
export const VersionTests: readonly IVersionTest[] = [
    ...GameDataTests, ...StorageTests, ...CallTests, ...FirstVisitTests, ...IsolationTests, ...DotNetEndTests,
    ...FailedStartTests, ...FileTests,
];