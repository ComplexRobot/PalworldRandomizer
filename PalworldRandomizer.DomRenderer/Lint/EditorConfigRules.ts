import Stylistic, { type UnprefixedRuleOptions } from "@stylistic/eslint-plugin";
import type { Rule } from "eslint";
import { FileSettings, type ISettingRule, type ReadSettings, SettingError } from "./FileSettings.ts";
import { CreateNamingRule } from "./NamingRule.ts";

/** Makes a setting rule that runs a rule of @stylistic with the options that the settings of each file give it. */
function Wrap<Name extends keyof UnprefixedRuleOptions>(name: Name, keys: readonly string[],
    options: (settings: FileSettings) => UnprefixedRuleOptions[Name] | null): ISettingRule {
    const rule = Stylistic.rules[name];
    return {
        Name: name,
        Keys: keys,
        Meta: { ...rule.meta, schema: [], defaultOptions: [] },
        Create: (context, settings) => {
            const ruleOptions = options(settings);

            if (ruleOptions === null) {
                return {};
            }

            return rule.create(Object.create(context, { options: { value: ruleOptions } }) as Rule.RuleContext);
        },
    };
}

/** The option always for true and never for false, as the spacing rules of @stylistic take it. */
function AlwaysOrNever(flag: boolean): "always" | "never" {
    return flag ? "always" : "never";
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
    const blocks = Wrap("brace-style", ["js_brace_style"],
        settings => [BraceAtEndOfLine(settings) ? "1tbs" : "allman"]);
    return {
        ...blocks,
        Create: (context, settings) => {
            const atEndOfLine = BraceAtEndOfLine(settings);
            return {
                ...blocks.Create(context, settings),
                TSInterfaceBody: (node: Rule.Node) => {
                    CheckOpeningBrace(context, node, atEndOfLine);
                },
            };
        },
    };
}

/** Creates the setting rule that a file starts with a byte order mark exactly when its charset is utf-8-bom. */
function CreateByteOrderMarkRule(): ISettingRule {
    return {
        Name: "charset",
        Keys: ["charset"],
        Meta: { type: "layout", schema: [] },
        Create: (context, settings) => {
            const wanted = settings.Choice("charset", ["utf-8", "utf-8-bom"]) === "utf-8-bom";
            return {
                Program: () => {
                    if (context.sourceCode.hasBOM !== wanted) {
                        context.report({
                            loc: { line: 1, column: 0 },
                            message: wanted ? "Expected a byte order mark." : "Unexpected byte order mark.",
                        });
                    }
                },
            };
        },
    };
}

/** Creates the setting rules of the layout keys that EditorConfig itself defines. */
function CreateLayoutRules(): readonly ISettingRule[] {
    return [
        CreateByteOrderMarkRule(),
        Wrap("linebreak-style", ["end_of_line"],
            settings => [settings.Choice("end_of_line", ["lf", "crlf"]) === "lf" ? "unix" : "windows"]),
        Wrap("indent", ["indent_style", "indent_size"], settings => [IndentOf(settings)]),
        Wrap("indent-binary-ops", ["indent_style", "indent_size"], settings => [IndentOf(settings)]),
        Wrap("eol-last", ["insert_final_newline"],
            settings => [settings.Flag("insert_final_newline") ? "always" : "never"]),
        Wrap("no-trailing-spaces", ["trim_trailing_whitespace"],
            settings => settings.Flag("trim_trailing_whitespace") ? [] : null),
        Wrap("max-len", ["max_line_length", "tab_width"], settings => {
            const length = settings.LineLength("max_line_length");
            return length === null ? null : [{ code: length, tabWidth: settings.Count("tab_width") }];
        }),
    ];
}

/** Creates the setting rules of the ReSharper keys for the layout of JavaScript and TypeScript. */
function CreateReSharperRules(): readonly ISettingRule[] {
    return [
        CreateBraceStyleRule(),
        Wrap("quotes", ["js_quote_style"], settings => [QuotesOf(settings)]),
        Wrap("semi", ["js_termination_style"], settings => EndsWithSemicolon(settings) ? ["always"] : ["never"]),
        Wrap("member-delimiter-style", ["js_termination_style"],
            settings => EndsWithSemicolon(settings) ? [] : [{ multiline: { delimiter: "none" } }]),
        Wrap("comma-spacing", ["js_space_before_comma", "js_space_after_comma"], settings => [{
            before: settings.Flag("js_space_before_comma"),
            after: settings.Flag("js_space_after_comma"),
        }]),
        Wrap("object-curly-spacing", ["js_space_within_object_literal_braces", "js_space_within_import_braces"],
            settings => {
                const imports = AlwaysOrNever(settings.Flag("js_space_within_import_braces"));
                const objects = AlwaysOrNever(settings.Flag("js_space_within_object_literal_braces"));
                return [objects, { overrides: { ImportDeclaration: imports, ExportNamedDeclaration: imports } }];
            }),
        Wrap("array-bracket-spacing", ["js_space_within_array_literal_brackets"],
            settings => [AlwaysOrNever(settings.Flag("js_space_within_array_literal_brackets"))]),
        Wrap("space-in-parens", ["js_space_within_parentheses"],
            settings => [AlwaysOrNever(settings.Flag("js_space_within_parentheses"))]),
        Wrap("arrow-spacing", ["js_space_before_arrow", "js_space_after_arrow"], settings => [{
            before: settings.Flag("js_space_before_arrow"),
            after: settings.Flag("js_space_after_arrow"),
        }]),
        Wrap("type-annotation-spacing",
            ["js_space_before_colon_in_type_annotation", "js_space_after_colon_in_type_annotation"], settings => [{
                before: settings.Flag("js_space_before_colon_in_type_annotation"),
                after: settings.Flag("js_space_after_colon_in_type_annotation"),
            }]),
        Wrap("key-spacing", ["js_space_before_property_colon", "js_space_after_property_colon"], settings => [{
            beforeColon: settings.Flag("js_space_before_property_colon"),
            afterColon: settings.Flag("js_space_after_property_colon"),
            ignoredNodes: ["TSTypeLiteral", "TSInterfaceBody", "ClassBody"],
        }]),
        Wrap("function-call-spacing", ["js_space_before_method_call_parentheses"],
            settings => settings.Flag("js_space_before_method_call_parentheses") ? ["always"] : ["never"]),
        Wrap("template-curly-spacing", ["js_space_within_template_argument"],
            settings => [AlwaysOrNever(settings.Flag("js_space_within_template_argument"))]),
        Wrap("space-infix-ops", ["js_space_around_binary_operator"], settings => {
            settings.RequireTrue("js_space_around_binary_operator");
            return [];
        }),
        Wrap("no-multi-spaces", ["js_extra_spaces"],
            settings => settings.Choice("js_extra_spaces", ["remove_all", "leave_all"]) === "remove_all" ? [] : null),
        Wrap("no-multiple-empty-lines", ["js_keep_blank_lines_in_code"],
            settings => [{ max: settings.Count("js_keep_blank_lines_in_code") }]),
    ];
}

/** Creates the setting rule that fails a file that `.editorconfig` gives a key that no lint rule reads. */
function CreateKnownKeysRule(knownKeys: ReadonlySet<string>): ISettingRule {
    return {
        Name: "known-keys",
        Keys: [],
        Meta: { type: "problem", schema: [] },
        Create: (context, settings) => ({
            Program: () => {
                settings.Keys().filter(key => !knownKeys.has(key)).forEach(key => {
                    ReportAtStart(context, `.editorconfig gives this file the key ${key}, which no lint rule reads.`);
                });
            },
        }),
    };
}

/** Reports the message at the start of the file that the rule checks. */
function ReportAtStart(context: Rule.RuleContext, message: string): void {
    context.report({ loc: { line: 1, column: 0 }, message });
}

/** The lint rule that runs the setting rule on each file with the settings that the file's own path gives it. */
function ToRuleModule(rule: ISettingRule, read: ReadSettings): Rule.RuleModule {
    return {
        meta: rule.Meta,
        create: context => {
            try {
                return rule.Create(context, new FileSettings(context.physicalFilename, read));
            } catch (error) {
                if (!(error instanceof SettingError)) {
                    throw error;
                }

                const message = error.message;
                return {
                    Program: () => {
                        ReportAtStart(context, message);
                    },
                };
            }
        },
    };
}

/**
 * Creates the lint rules of the EditorConfig keys, by name, which read the settings of each file with the reader. The
 * naming rule skips the names of the stand-ins for outside APIs, given as paths relative to the folder.
 */
export function CreateEditorConfigRules(read: ReadSettings, folder: string,
    standIns: readonly string[]): Readonly<Record<string, Rule.RuleModule>> {
    const settingRules = [...CreateLayoutRules(), ...CreateReSharperRules(), CreateNamingRule(folder, standIns)];
    const knownKeys: ReadonlySet<string> = new Set(settingRules.flatMap(rule => rule.Keys));
    const allRules = [...settingRules, CreateKnownKeysRule(knownKeys)];
    return Object.fromEntries(allRules.map(rule => [rule.Name, ToRuleModule(rule, read)] as const));
}