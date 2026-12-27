import type { ReactNode } from "react";
import type { PanelName } from "./PanelName.ts";

/** What the panels of a page hold, by their names. A panel that is not among them is empty. */
export type PanelContents = Readonly<Partial<Record<PanelName, ReactNode>>>;