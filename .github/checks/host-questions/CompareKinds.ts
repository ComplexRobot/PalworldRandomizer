import { CoveredAnswers } from "../made-up-host/CoveredAnswers.ts";
import type { MadeUpSystem } from "../made-up-host/MadeUpSystem.ts";

/** What a problem of the list starts with. */
const _start = "made-up-host/CoveredAnswers.ts does not hold what the questions got.";

/** The kinds of answers that the list has for the system. */
function ListedKinds(system: MadeUpSystem): readonly string[] {
    return Object.entries(CoveredAnswers).filter(([, systems]) => systems?.includes(system) === true)
        .map(([kind]) => kind);
}

/** The problem with the lines, or null for none. */
function ProblemWith(lines: readonly string[]): string | null {
    return lines.length === 0 ? null : [_start, ...[...lines].sort()].join("\n");
}

/** Names each kind that the real host of the system gave in a start and that the list lacks, or gives null. */
export function UnlistedProblem(system: MadeUpSystem, kinds: readonly string[]): string | null {
    const listed = ListedKinds(system);
    return ProblemWith(kinds.filter(kind => !listed.includes(kind))
        .map(kind => `Add ${system} to this answer: ${kind}`));
}

/** Names each kind that the list has for the system and that its real host gave in no start, or gives null. */
export function UnaskedProblem(system: MadeUpSystem, kinds: readonly string[]): string | null {
    return ProblemWith(ListedKinds(system).filter(kind => !kinds.includes(kind))
        .map(kind => `Remove ${system} from this answer, or ask for it: ${kind}`));
}