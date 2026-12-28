import type { ReactNode } from "react";
import type { Texts } from "../Texts/Texts.ts";
import { CategoryTitle } from "./CategoryRules.ts";
import type { PageCategory } from "./PageCategory.ts";

/** What the list of the categories shows and does. */
interface ICategoryListProperties {
    /** The categories of the page, in their order. */
    readonly Categories: readonly PageCategory[];

    /** The category that the page shows. */
    readonly Current: PageCategory;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the category that the user chose. */
    readonly OnOpen: (category: PageCategory) => void;
}

/** The categories of a page, one button below the other. A screen reader tells which one shows. */
export function CategoryList(properties: ICategoryListProperties): ReactNode {
    return <ul className="category-list">
        {properties.Categories.map(category => <li key={category}>
            <button type="button" className="category" aria-current={category === properties.Current} onClick={() => {
                properties.OnOpen(category);
            }}>
                {CategoryTitle(category, properties.Texts)}
            </button>
        </li>)}
    </ul>;
}