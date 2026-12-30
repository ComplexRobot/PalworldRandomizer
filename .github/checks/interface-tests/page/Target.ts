import type { IPoint } from "../../../../PalworldRandomizer.DomRenderer/UI/Shared/IPoint.ts";

/** What the user points at: an element, a place, or what a look finds, for which the user waits. */
export type Target = Element | IPoint | (() => Element | IPoint | null);