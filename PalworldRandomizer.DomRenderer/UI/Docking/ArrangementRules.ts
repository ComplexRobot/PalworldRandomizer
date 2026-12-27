import type { Arrangement } from "./Arrangement.ts";
import type { Edge } from "./Edge.ts";

/** The arrangement of the part of the name alone. */
export function PartAlone(part: string): Arrangement {
    return { Kind: "Part", Share: 1, Part: part, IsHidden: false };
}

/** Puts the part of the name at the edge of the whole arrangement, where it takes the share of the width or height. */
export function PutAtEdge(arrangement: Arrangement, part: string, edge: Edge, share: number): Arrangement {
    const added: Arrangement = { ...PartAlone(part), Share: share };
    const others: Arrangement = { ...arrangement, Share: 1 - share };
    return {
        Kind: edge === "Left" || edge === "Right" ? "Row" : "Column",
        Share: 1,
        Areas: edge === "Left" || edge === "Top" ? [added, others] : [others, added],
    };
}

/** The names of the parts of the arrangement, from the left to the right and from the top to the bottom. */
export function PartNames(arrangement: Arrangement): readonly string[] {
    return arrangement.Kind === "Part" ? [arrangement.Part] : arrangement.Areas.flatMap(PartNames);
}

/** Whether every part of the arrangement is hidden. */
export function IsHidden(arrangement: Arrangement): boolean {
    return arrangement.Kind === "Part" ? arrangement.IsHidden : arrangement.Areas.every(IsHidden);
}

/** Hides the part of the name or opens it again, and leaves the others as they are. */
export function SetHidden(arrangement: Arrangement, part: string, isHidden: boolean): Arrangement {
    if (arrangement.Kind === "Part") {
        return arrangement.Part === part ? { ...arrangement, IsHidden: isHidden } : arrangement;
    }

    return { ...arrangement, Areas: arrangement.Areas.map(area => SetHidden(area, part, isHidden)) };
}

/**
 * The arrangement without the part of the name, whose neighbors take its room by their shares, or null when it holds no
 * other part.
 */
export function WithoutPart(arrangement: Arrangement, part: string): Arrangement | null {
    if (arrangement.Kind === "Part") {
        return arrangement.Part === part ? null : arrangement;
    }

    const areas = arrangement.Areas.map(area => WithoutPart(area, part)).filter(area => area !== null);
    const [first, second] = areas;

    if (first === undefined) {
        return null;
    }

    if (second === undefined) {
        return { ...first, Share: arrangement.Share };
    }

    const whole = areas.reduce((sum, area) => sum + area.Share, 0);
    return { ...arrangement, Areas: areas.map(area => ({ ...area, Share: area.Share / whole })) };
}