import type { ReactNode } from "react";
import { SymbolText } from "./SymbolText.tsx";

/** What a warning block shows. */
interface IWarningBlockProperties {
    /** What the user has to know. */
    readonly Text: string;
}

/** A warning that always shows, beside the symbol of a warning. */
export function WarningBlock(properties: IWarningBlockProperties): ReactNode {
    return <p className="warning-block">
        <SymbolText Name="Warning" />
        <span>{properties.Text}</span>
    </p>;
}