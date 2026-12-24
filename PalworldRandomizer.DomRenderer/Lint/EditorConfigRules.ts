import Stylistic, { type UnprefixedRuleOptions } from "@stylistic/eslint-plugin";
import type { Rule } from "eslint";
import { FileSettings } from "./FileSettings.ts";
import type { ISettingRule } from "./ISettingRule.ts";
import { CreateNamingRule } from "./NamingRule.ts";
import type { ReadSettings } from "./ReadSettings.ts";
import { RunRule } from "./RuleRunner.ts";
import { SettingError } from "./SettingError.ts";

/**
 * The keys that `.editorconfig` gives TypeScript files and no lint rule reads: those that the Python checks read for
 * every file type, and tab_width, which the editorconfig package fills in from indent_size.
 */
export const KeysOfOtherChecks: readonly string[] = [
    "charset", "end_of_line", "max_line_length", "tab_width", "trim_trailing_whitespace",
];

/** Makes a setting rule that runs a rule of @stylistic with the options that the settings of each file give it. */
function SettingRuleOf<Name extends keyof UnprefixedRuleOptions>(name: Name, keys: readonly string[],
    options: (settings: FileSettings) => UnprefixedRuleOptions[Name] | null): ISettingRule {
    const rule = Stylistic.rules[name];
    return {
        Name: name,
        Keys: keys,
        Meta: { ...rule.meta, schema: [], defaultOptions: [] },

        /** Runs the rule of @stylistic, or nothing when the settings ask for no check. */
        Create(context, settings) {
            const ruleOptions = options(settings);
            return ruleOptions === null ? {} : RunRule(rule, context, ruleOptions);
        },
    };
}

/** The one option always for true and never for false, as the spacing rules of @stylistic take it. */
function AlwaysOrNever(flag: boolean): ["always"] | ["never"] {
    return flag ? ["always"] : ["never"];
}

/** The quotes that js_quote_style asks for, as the rule quotes takes them. */
function QuotesOf(settings: FileSettings): "double" | "single" {
    const style = settings.Choice("js_quote_style", ["doublequoted", "double_quoted", "singlequoted", "single_quoted"]);
    return style === "doublequoted" || style === "double_quoted" ? "double" : "single";
}

/** Whether js_termination_style asks for a semicolon after each statement and member. */
function EndsWithSemicolon(settings: FileSettings): boolean {
    return settings.Choice("js_termination_style", ["ensure_semicolon", "drop_semicolon"]) === "ensure_semicolon";
}

/** The indentation that indent_style and indent_size ask for, as the indent rules of @stylistic take it. */
function IndentOf(settings: FileSettings): number | "tab" {
    return settings.Choice("indent_style", ["space", "tab"]) === "space" ? settings.Count("indent_size") : "tab";
}

/** Whether js_brace_style asks for an opening brace at the end of the line before it rather than on the next line. */
function BraceAtEndOfLine(settings: FileSettings): boolean {
    return settings.Choice("js_brace_style", ["end_of_line", "next_line"]) === "end_of_line";
}

/** Reports the opening brace of the body when it does not sit where js_brace_style asks for it. */
function CheckOpeningBrace(context: Rule.RuleContext, body: Rule.Node, atEndOfLine: boolean): void {
    const sourceCode = context.sourceCode;
    const brace = sourceCode.getFirstToken(body);
    const before = brace === null ? null : sourceCode.getTokenBefore(brace);

    if (brace === null || before === null || (before.loc.end.line === brace.loc.start.line) === atEndOfLine) {
        return;
    }

    const message = atEndOfLine ? "Put the opening brace at the end of the line before it."
        : "Put the opening brace on its own line.";
    context.report({ loc: brace.loc, message });
}

/**
 * Creates the setting rule of js_brace_style, which runs brace-style of @stylistic and also checks the opening brace
 * of an interface body, which brace-style skips and no rule of @stylistic or typescript-eslint checks.
 */
function CreateBraceStyleRule(): ISettingRule {
    const blocks = SettingRuleOf("brace-style", ["js_brace_style"],
        settings => [BraceAtEndOfLine(settings) ? "1tbs" : "allman"]);
    return {
        ...blocks,

        /** Runs brace-style of @stylistic and checks the interface bodies too. */
        Create(context, settings) {
            const atEndOfLine = BraceAtEndOfLine(settings);
            return {
                ...blocks.Create(context, settings),

                /** Checks the opening brace of the interface body. */
                TSInterfaceBody(node: Rule.Node) {
                    CheckOpeningBrace(context, node, atEndOfLine);
                },
            };
        },
    };
}

/** Creates the setting rules of the layout keys that EditorConfig itself defines and the lint reads. */
function CreateLayoutRules(): readonly ISettingRule[] {
    return [
        SettingRuleOf("indent", ["indent_style", "indent_size"], settings => [IndentOf(settings)]),
        SettingRuleOf("indent-binary-ops", ["indent_style", "indent_size"], settings => [IndentOf(settings)]),
        SettingRuleOf("eol-last", ["insert_final_newline"],
            settings => AlwaysOrNever(settings.Flag("insert_final_newline"))),
    ];
}

/** Creates the setting rules of the ReSharper keys for the layout of JavaScript and TypeScript. */
function CreateReSharperRules(): readonly ISettingRule[] {
    return [
        CreateBraceStyleRule(),
        SettingRuleOf("quotes", ["js_quote_style"], settings => [QuotesOf(settings)]),
        SettingRuleOf("jsx-quotes", ["js_quote_style"], settings => [`prefer-${QuotesOf(settings)}`]),
        SettingRuleOf("semi", ["js_termination_style"], settings => AlwaysOrNever(EndsWithSemicolon(settings))),
        SettingRuleOf("member-delimiter-style", ["js_termination_style"],
            settings => EndsWithSemicolon(settings) ? [] : [{ multiline: { delimiter: "none" } }]),
        SettingRuleOf("comma-spacing", ["js_space_before_comma", "js_space_after_comma"], settings => [{
            before: settings.Flag("js_space_before_comma"),
            after: settings.Flag("js_space_after_comma"),
        }]),
        SettingRuleOf("object-curly-spacing",
            ["js_space_within_object_literal_braces", "js_space_within_import_braces"], settings => {
                const [imports] = AlwaysOrNever(settings.Flag("js_space_within_import_braces"));
                const [objects] = AlwaysOrNever(settings.Flag("js_space_within_object_literal_braces"));
                return [objects, { overrides: { ImportDeclaration: imports, ExportNamedDeclaration: imports } }];
            }),
        SettingRuleOf("array-bracket-spacing", ["js_space_within_array_literal_brackets"],
            settings => AlwaysOrNever(settings.Flag("js_space_within_array_literal_brackets"))),
        SettingRuleOf("space-in-parens", ["js_space_within_parentheses"],
            settings => AlwaysOrNever(settings.Flag("js_space_within_parentheses"))),
        SettingRuleOf("arrow-spacing", ["js_space_before_arrow", "js_space_after_arrow"], settings => [{
            before: settings.Flag("js_space_before_arrow"),
            after: settings.Flag("js_space_after_arrow"),
        }]),
        SettingRuleOf("type-annotation-spacing",
            ["js_space_before_colon_in_type_annotation", "js_space_after_colon_in_type_annotation"], settings => [{
                before: settings.Flag("js_space_before_colon_in_type_annotation"),
                after: settings.Flag("js_space_after_colon_in_type_annotation"),
            }]),
        SettingRuleOf("key-spacing", ["js_space_before_property_colon", "js_space_after_property_colon"],
            settings => [{
                beforeColon: settings.Flag("js_space_before_property_colon"),
                afterColon: settings.Flag("js_space_after_property_colon"),
                ignoredNodes: ["TSTypeLiteral", "TSInterfaceBody", "ClassBody"],
            }]),
        SettingRuleOf("function-call-spacing", ["js_space_before_method_call_parentheses"],
            settings => AlwaysOrNever(settings.Flag("js_space_before_method_call_parentheses"))),
        SettingRuleOf("template-curly-spacing", ["js_space_within_template_argument"],
            settings => AlwaysOrNever(settings.Flag("js_space_within_template_argument"))),
        SettingRuleOf("space-infix-ops", ["js_space_around_binary_operator"], settings => {
            settings.RequireTrue("js_space_around_binary_operator");
            return [];
        }),
        SettingRuleOf("no-multi-spaces", ["js_extra_spaces"],
            settings => settings.Choice("js_extra_spaces", ["remove_all", "leave_all"]) === "remove_all" ? [] : null),
        SettingRuleOf("no-multiple-empty-lines", ["js_keep_blank_lines_in_code"],
            settings => [{ max: settings.Count("js_keep_blank_lines_in_code") }]),
    ];
}

/** Reports the message at the start of the file that the rule checks. */
function ReportAtStart(context: Rule.RuleContext, message: string): void {
    context.report({ loc: { line: 1, column: 0 }, message });
}

/** Creates the setting rule that fails a file that `.editorconfig` gives a key that no check reads. */
function CreateKnownKeysRule(knownKeys: ReadonlySet<string>): ISettingRule {
    return {
        Name: "known-keys",
        Keys: [],
        Meta: { type: "problem", schema: [] },

        /** Reports the keys at the root of the syntax tree. */
        Create(context, settings) {
            return {
                /** Reports each key of the file that no check reads. */
                Program() {
                    settings.Keys().filter(key => !knownKeys.has(key)).forEach(key => {
                        ReportAtStart(context, `.editorconfig gives this file the key ${key}, which no check reads.`);
                    });
                },
            };
        },
    };
}

/** The lint rule that runs the setting rule on each file with the settings that the file's own path gives it. */
function ToRuleModule(rule: ISettingRule, read: ReadSettings): Rule.RuleModule {
    return {
        meta: rule.Meta,

        /** Runs the setting rule, or reports at the start of the file what is wrong with a setting that it reads. */
        create(context) {
            try {
                return rule.Create(context, new FileSettings(context.physicalFilename, read));
            } catch (error) {
                if (!(error instanceof SettingError)) {
                    throw error;
                }

                const message = error.message;
                return {
                    /** Reports what is wrong with the setting. */
                    Program() {
                        ReportAtStart(context, message);
                    },
                };
            }
        },
    };
}

/**
 * Creates the lint rules of the EditorConfig keys, by name, which read the settings of each file with the reader. The
 * abbreviation is the regular expression that the names of the naming rule may not match.
 */
export function CreateEditorConfigRules(read: ReadSettings,
    abbreviation: string): Readonly<Record<string, Rule.RuleModule>> {
    const settingRules = [...CreateLayoutRules(), ...CreateReSharperRules(), CreateNamingRule(abbreviation)];
    const knownKeys: ReadonlySet<string> = new Set([...settingRules.flatMap(rule => rule.Keys), ...KeysOfOtherChecks]);
    const allRules = [...settingRules, CreateKnownKeysRule(knownKeys)];
    return Object.fromEntries(allRules.map(rule => [rule.Name, ToRuleModule(rule, read)] as const));
}