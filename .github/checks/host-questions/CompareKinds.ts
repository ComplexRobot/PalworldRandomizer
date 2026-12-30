import { CoveredAnswers } from "../made-up-host/CoveredAnswers.ts";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";

/** What is wrong with the list of the covered answers for the system, by what its real host gave, or null. */
export function CompareKinds(system: MadeUpSystem, kinds: ReadonlySet<string>): string | null {
    const listed = Object.entries(CoveredAnswers).filter(([, systems]) => systems?.includes(system) === true)
        .map(([kind]) => kind);
    const missing = [...kinds].filter(kind => !listed.includes(kind)).sort();
    const never = listed.filter(kind => !kinds.has(kind)).sort();
    const lines = [
        ...missing.map(kind => `Add ${system} to this answer: ${kind}`),
        ...never.map(kind => `Remove ${system} from this answer, or ask for it: ${kind}`),
    ];
    return lines.length === 0 ? null
        : `made-up-host/CoveredAnswers.ts does not hold what the questions got.\n${lines.join("\n")}`;
}