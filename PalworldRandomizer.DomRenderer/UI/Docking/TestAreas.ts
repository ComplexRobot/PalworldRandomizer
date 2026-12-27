import type { Arrangement } from "./Arrangement.ts";

/** An open part of the name with the share. */
export function Part(name: string, share = 1): Arrangement {
    return { Kind: "Part", Share: share, Part: name, IsHidden: false };
}

/** A row of the areas with the share. */
export function Row(share: number, ...areas: readonly Arrangement[]): Arrangement {
    return { Kind: "Row", Share: share, Areas: areas };
}

/** A column of the areas with the share. */
export function Column(share: number, ...areas: readonly Arrangement[]): Arrangement {
    return { Kind: "Column", Share: share, Areas: areas };
}