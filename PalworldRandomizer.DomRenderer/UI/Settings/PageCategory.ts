import type { CategoriesOf } from "./CategoriesOf.ts";

/** A category of any page that has categories, which also names the text of its title. */
export type PageCategory = (typeof CategoriesOf)[keyof typeof CategoriesOf][number];