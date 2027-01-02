import type { ICSharpRun } from "./ICSharpRun.ts";
import { MergeResults } from "./MergeResults.ts";

/** The characters that XML writes in another way. The one for & comes last, because the others start with it. */
const _entities = [["&lt;", "<"], ["&gt;", ">"], ["&quot;", "\""], ["&#xD;", ""], ["&amp;", "&"]] as const;

/** The text that the XML stands for. */
function Decode(xml: string): string {
    return _entities.reduce((text, [entity, character]) => text.replaceAll(entity, character), xml);
}

/** What the pattern finds in the XML in its brackets, or an empty text when it finds nothing. */
function Find(xml: string, pattern: RegExp): string {
    return Decode(pattern.exec(xml)?.[1] ?? "");
}

/** The name of the test without the values of its case. */
export function MethodOf(name: string): string {
    return name.replace(/\(.*$/s, "");
}

/** The class of each test, by the ID of the test. */
function ReadClasses(xml: string): ReadonlyMap<string, string> {
    return new Map(xml.split("<UnitTest ").slice(1).map(test =>
        [Find(test, / id="([^"]*)"/), Find(test, / className="([^"]*)"/)] as const));
}

/** Why the case failed, with its values, or null when it passed. */
function FailureOf(result: string): string | null {
    const lines = [
        Find(result, / testName="([^"]*)"/), Find(result, /<Message>(.*?)<\/Message>/s),
        Find(result, /<StackTrace>(.*?)<\/StackTrace>/s),
    ];
    return Find(result, / outcome="([^"]*)"/) === "Passed" ? null : lines.join("\n");
}

/** The errors of the run itself, which belong to no test. */
function ReadAbort(xml: string): string {
    return xml.split("<RunInfo ").slice(1).filter(info => Find(` ${info}`, / outcome="([^"]*)"/) === "Error")
        .map(info => Find(info, /<Text>(.*?)<\/Text>/s)).join("\n");
}

/**
 * Reads the results of dotnet test in the format trx. A test with several cases counts once and fails when one of them
 * does.
 */
export function ReadCSharpResults(xml: string): ICSharpRun {
    const classes = ReadClasses(xml);
    const results = xml.split("<UnitTestResult ").slice(1).map(result => {
        const id = Find(` ${result}`, / testId="([^"]*)"/);
        const name = `${classes.get(id) ?? ""}.${MethodOf(Find(result, / testName="([^"]*)"/))}`;
        return [name, FailureOf(result)] as const;
    });
    return { Failures: MergeResults(results), Abort: ReadAbort(xml) };
}