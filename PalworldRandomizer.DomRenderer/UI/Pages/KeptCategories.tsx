import { Activity, type ReactNode, useState } from "react";

/** What the kept categories of a page show. */
interface IKeptCategoriesProperties<Category extends string> {
    /** The category that shows. */
    readonly Current: Category;

    /** Draws the category. */
    readonly Draw: (category: Category) => ReactNode;
}

/**
 * The categories of a page that the user has opened, of which only the current one shows. The others stay in the
 * document, hidden, so that each comes back as the user left it, whatever it holds. A category is drawn when the user
 * opens it for the first time. HiddenCategory.ts tells by the attribute hidden which ones do not show.
 */
export function KeptCategories<Category extends string>(properties: IKeptCategoriesProperties<Category>): ReactNode {
    const { Current: current, Draw: draw } = properties;
    const [opened, setOpened] = useState<readonly Category[]>([current]);

    if (!opened.includes(current)) {
        setOpened([...opened, current]);
    }

    return opened.map(category => <div key={category} hidden={category !== current}>
        <Activity mode={category === current ? "visible" : "hidden"}>{draw(category)}</Activity>
    </div>);
}