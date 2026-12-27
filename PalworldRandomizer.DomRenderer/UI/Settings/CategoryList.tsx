import type { ReactNode } from "react";
import type { Texts } from "../Texts/Texts.ts";
import { CategoryTitle } from "./CategoryRules.ts";
import { SettingsCategories, type SettingsCategory } from "./SettingsCategory.ts";

/** What the list of the categories shows and does. */
interface ICategoryListProperties {
    /** The category that the page shows. */
    readonly Current: SettingsCategory;

    /** The texts of the UI. */
    readonly Texts: Texts;

    /** Opens the category that the user chose. */
    readonly OnOpen: (category: SettingsCategory) => void;
}

/** The categories of the Settings page, one button below the other. A screen reader tells which one shows. */
export function CategoryList(properties: ICategoryListProperties): ReactNode {
    return <ul className="category-list">
        {SettingsCategories.map(category => <li key={category}>
            <button type="button" className="category" aria-current={category === properties.Current} onClick={() => {
                properties.OnOpen(category);
            }}>
                {CategoryTitle(category, properties.Texts)}
            </button>
        </li>)}
    </ul>;
}