import type { PageCategory } from "./PageCategory.ts";

/** The categories of one page, in the order of its list. The page opens with the first one. */
export type PageCategories<Category extends PageCategory = PageCategory> = readonly [Category, ...Category[]];