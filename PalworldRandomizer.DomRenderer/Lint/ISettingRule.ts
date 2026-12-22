import type { Rule } from "eslint";
import type { FileSettings } from "./FileSettings.ts";

/** A lint rule whose options come from the EditorConfig settings of the file it checks. */
export interface ISettingRule {
    /** The name of the rule after the prefix editorconfig/. */
    readonly Name: string;

    /** The EditorConfig keys that the rule reads. */
    readonly Keys: readonly string[];

    /** The metadata of the rule, without options, since the settings of each file give them. */
    readonly Meta: Rule.RuleMetaData;

    /** Creates the listeners of the rule for one file from its context and its settings. */
    readonly Create: (context: Rule.RuleContext, settings: FileSettings) => Rule.RuleListener;
}