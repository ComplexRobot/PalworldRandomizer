import type { ReactNode } from "react";
import type { Arrangement } from "../Docking/Arrangement.ts";
import { PartNames } from "../Docking/ArrangementRules.ts";
import { DockedBorders } from "../Docking/DockedBorders.tsx";
import type { IAreaSize } from "../Docking/IAreaSize.ts";
import type { ITabCommands } from "../Tabs/ITabCommands.ts";
import type { ITabState } from "../Tabs/ITabState.ts";
import type { Texts } from "../Texts/Texts.ts";
import { PartTitle } from "./PartTitle.ts";

/** What the borders between the pages show and do. */
interface IPageBordersProperties {
    /** The tabs of the window. */
    readonly Tabs: Pick<ITabCommands, "ChangePageSizes">;

    /** The state of the tabs, whose pages the area shows. */
    readonly State: ITabState;

    /** The arrangement of these pages. */
    readonly Arrangement: Arrangement;

    /** The arrangement with the sizes that the user sees. */
    readonly Shown: Arrangement;

    /** The size of the page area, or null while it is unknown. */
    readonly Size: IAreaSize | null;

    /** The texts of the UI. */
    readonly Texts: Texts;
}

/**
 * The borders between the pages that show, which are those between the parts of a page. When a page comes or goes, all
 * of them are drawn anew. That ends a drag, whose sizes belong to the pages from before.
 */
export function PageBorders(properties: IPageBordersProperties): ReactNode {
    const { State: state, Arrangement: arrangement, Size: size, Tabs: tabs, Texts: texts } = properties;
    return size !== null && <DockedBorders key={PartNames(arrangement).join()} Arrangement={arrangement}
        Shown={properties.Shown} Size={size} NameOf={part => PartTitle(state, part, texts)} OnChange={change => {
            tabs.ChangePageSizes(change);
        }} />;
}