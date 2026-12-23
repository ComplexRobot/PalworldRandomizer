import type { ReactNode } from "react";

/** What a title page shows. */
interface ITitlePageProperties {
    /** The title of the page. */
    readonly Title: string;
}

/** A page that shows its title alone, in the place of a page of the app that is not built yet. */
export function TitlePage(properties: ITitlePageProperties): ReactNode {
    return <h1 className="page-title">{properties.Title}</h1>;
}