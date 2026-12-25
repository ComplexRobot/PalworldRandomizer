import type { Rule } from "eslint";

/** Whether to pass on a report of a rule that another rule runs. */
export type ReportFilter = (descriptor: Rule.ReportDescriptor) => boolean;