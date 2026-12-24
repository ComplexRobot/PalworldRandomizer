import TypeScriptPlugin from "@typescript-eslint/eslint-plugin";
import type { Rule } from "eslint";
import ts from "typescript";
import type { FileSettings } from "./FileSettings.ts";
import type { ISettingRule } from "./ISettingRule.ts";
import { MergeListeners, RuleOf, RunRule } from "./RuleRunner.ts";
import { InDeclareBlock, KeepAtTsNode, ProgramListener, ReportAt, VisitAll } from "./TypedRules.ts";

/** A kind of name, which one naming key gives a style. */
type NameKind = "Types" | "Interfaces" | "Members" | "PrivateFields" | "LocalsParameters";

/** The capitalization of a naming style, by the name of the format of naming-convention that checks it. */
type Capitalization = "PascalCase" | "camelCase";

/** A selection of names of naming-convention of typescript-eslint, as its documentation describes it. */
declare interface INamingSelection {
    /** The kinds of declarations whose names the selection picks. */
    readonly selector: string | readonly string[];

    /** The modifiers that each name of the selection carries. */
    readonly modifiers?: readonly string[];
}

/** A regular expression that a name must match or must not match, as naming-convention takes it. */
declare interface INamingPattern {
    /** The regular expression, without slashes. */
    readonly regex: string;

    /** Whether the name must match the regular expression rather than not match it. */
    readonly match: boolean;
}

/** An option of naming-convention: a selection of names and how they must be written. */
declare interface INamingSelector extends INamingSelection {
    /** The formats of which each name must match one after its prefix, or null for any. */
    readonly format: readonly Capitalization[] | null;

    /** The prefixes of which each name must start with one, or none for no prefix. */
    readonly prefix?: readonly string[];

    /** The regular expression that each name must match or must not match. */
    readonly custom?: INamingPattern;
}

/** A naming style: the prefix and the capitalization that a style definition of `.editorconfig` gives it. */
interface INamingStyle {
    /** The prefix that each name of the style starts with, or none. */
    readonly Prefixes: readonly string[];

    /** The capitalization of the name after the prefix. */
    readonly Capitalization: Capitalization;
}

/** A kind of name: the naming key that gives its style and the selections of naming-convention that pick it. */
interface INameKind {
    /** The naming key of `.editorconfig` that gives the style of the kind. */
    readonly Key: string;

    /** The selections of the names of the kind. */
    readonly Selections: readonly INamingSelection[];
}

/** The naming styles that the naming keys may give, by name, as the dotnet_naming_style keys of `.editorconfig` set. */
const _styles: ReadonlyMap<string, INamingStyle> = new Map<string, INamingStyle>([
    ["pascal_case", { Prefixes: [], Capitalization: "PascalCase" }],
    ["begins_with_i", { Prefixes: ["I"], Capitalization: "PascalCase" }],
    ["camel_case", { Prefixes: [], Capitalization: "camelCase" }],
    ["underscore_camel_case", { Prefixes: ["_"], Capitalization: "camelCase" }],
]);

/** Each kind of name. A module variable that a module exports in any way is a member. */
const _kinds: Readonly<Record<NameKind, INameKind>> = {
    Types: { Key: "palworld_ts_naming_types", Selections: [{ selector: ["class", "typeAlias", "typeParameter"] }] },
    Interfaces: { Key: "palworld_ts_naming_interfaces", Selections: [{ selector: "interface" }] },
    Members: {
        Key: "palworld_ts_naming_members",
        Selections: [
            { selector: ["memberLike", "function"] },
            { selector: "variable", modifiers: ["global", "exported"] },
        ],
    },
    PrivateFields: {
        Key: "palworld_ts_naming_private_fields",
        Selections: [
            { selector: ["classProperty", "parameterProperty"], modifiers: ["private"] },
            { selector: "classProperty", modifiers: ["#private"] },
            { selector: "variable", modifiers: ["global"] },
        ],
    },
    LocalsParameters: {
        Key: "palworld_ts_naming_locals_parameters",
        Selections: [{ selector: ["variable", "parameter"] }, { selector: "import", modifiers: ["namespace"] }],
    },
};

/**
 * The names that naming-convention leaves to the check of aliases or leaves alone: default imports, which take the
 * style of what they name, and names that need quotes, which are no identifiers.
 */
const _exemptions: readonly INamingSelector[] = [
    { selector: "import", modifiers: ["default"], format: null },
    { selector: "memberLike", modifiers: ["requiresQuotes"], format: null },
];

/** The pattern of a name that is a single letter, after an underscore if it has one. */
const _singleLetter = "^_?.$";

/** The options of naming-convention that fail a single letter as any name but that of a type parameter. */
const _singleLetterSelectors: readonly INamingSelector[] = [
    { selector: "default", format: null, custom: { regex: _singleLetter, match: false } },
    { selector: "typeParameter", format: null },
    ..._exemptions,
];

/** The name that an export under another name takes to be the default export, which the language fixes. */
const _defaultExport = "default";

/** The interfaces of React's types that declare what React itself names: key, reference, children and events. */
const _reactInterfaces: readonly string[] = ["Attributes", "RefAttributes", "DOMAttributes"];

/** The name of an element of HTML, which takes every property of the interfaces of React. */
const _plainElement = "div";

/** The name of a React hook: use and then a name in PascalCase, which React's own rules of hooks require. */
const _hookName = /^use[A-Z][A-Za-z0-9]*$/;

/** The name in a call of a hook: that of a hook, or of the hook of React that is only called use. */
const _calledHookName = /^use(?:[A-Z]|$)/;

/**
 * The option of naming-convention that checks the names of the selection against the style, and fails a name that holds
 * the abbreviation after its prefix.
 */
function SelectorOf(selection: INamingSelection, style: INamingStyle, abbreviation: string): INamingSelector {
    const custom: INamingPattern = { regex: abbreviation, match: false };
    return { ...selection, format: [style.Capitalization], prefix: style.Prefixes, custom };
}

/**
 * Whether the name has a prefix of the style and after that its capitalization and no part that the abbreviation
 * matches, as naming-convention checks it.
 */
function MatchesStyle(name: string, style: INamingStyle, abbreviation: string): boolean {
    const prefix = style.Prefixes.find(candidate => name.startsWith(candidate));

    if (style.Prefixes.length > 0 && prefix === undefined) {
        return false;
    }

    const rest = name.slice(prefix?.length ?? 0);

    if (new RegExp(abbreviation, "u").test(rest)) {
        return false;
    }

    const first = rest.charAt(0);
    const capitalized = style.Capitalization === "PascalCase" ? first.toUpperCase() : first.toLowerCase();
    return first === capitalized && !rest.includes("_");
}

/** Whether the node declares an outside API: in a declare block, a package or the standard library. */
function IsOutsideApi(node: ts.Node, program: ts.Program): boolean {
    const file = node.getSourceFile();
    return InDeclareBlock(node) || program.isSourceFileFromExternalLibrary(file)
        || program.isSourceFileDefaultLibrary(file);
}

/** Whether the declarations are not empty and each of them declares an outside API. */
function AreOutsideApis(declarations: readonly ts.Node[], program: ts.Program): boolean {
    return declarations.length > 0 && declarations.every(declaration => IsOutsideApi(declaration, program));
}

/** Whether an outside API declares the type, by its alias or by its own declarations. */
function IsOutsideType(type: ts.Type, program: ts.Program): boolean {
    return AreOutsideApis([...type.aliasSymbol?.declarations ?? [], ...type.getSymbol()?.declarations ?? []], program);
}

/**
 * Whether an outside API names the properties of the mapped type: it declares the type and gives it no type arguments
 * from the code that uses it, such as the keys of a Record.
 */
function NamesMappedProperties(type: ts.Type, program: ts.Program): boolean {
    return IsOutsideType(type, program) && (type.aliasTypeArguments ?? []).length === 0;
}

/** The types that fix the names of the members of the class, interface or object literal that holds the member. */
function ContractTypes(member: ts.Node, checker: ts.TypeChecker): readonly ts.Type[] {
    const owner = member.parent;

    if (ts.isClassLike(owner) || ts.isInterfaceDeclaration(owner)) {
        const heritage = (owner.heritageClauses ?? []).flatMap(clause => clause.types);
        return heritage.map(type => checker.getTypeAtLocation(type));
    }

    if (ts.isObjectLiteralExpression(owner)) {
        const contextual = checker.getContextualType(owner);
        return contextual === undefined ? [] : [contextual];
    }

    return [];
}

/** The type with each member of the unions and intersections inside it, at any depth. */
function PartsOf(type: ts.Type): readonly ts.Type[] {
    return type.isUnionOrIntersection() ? [type, ...type.types.flatMap(PartsOf)] : [type];
}

/** Whether one of the types, or one of their parts, declares the name as an outside API. */
function IsFixedOutside(types: readonly ts.Type[], name: string, program: ts.Program): boolean {
    const checker = program.getTypeChecker();
    return types.flatMap(PartsOf).some(type => {
        const property = checker.getPropertyOfType(type, name);

        if (property === undefined) {
            return checker.getIndexInfosOfType(type).some(info => info.declaration === undefined
                ? IsOutsideType(type, program)
                : IsOutsideApi(info.declaration, program));
        }

        const declarations = property.declarations ?? [];
        return declarations.length === 0 ? NamesMappedProperties(type, program) : AreOutsideApis(declarations, program);
    });
}

/** Whether the type, as the context of an object literal, gives its members no names: it is missing, unknown or any. */
function IsOpen(type: ts.Type | undefined): boolean {
    return type === undefined || (type.flags & (ts.TypeFlags.Unknown | ts.TypeFlags.Any)) !== 0;
}

/** Whether an outside API fixes the name of the member, directly or as part of a value it fixes the name of. */
function IsFixedByContract(name: string, member: ts.Node, program: ts.Program): boolean {
    const checker = program.getTypeChecker();

    if (IsFixedOutside(ContractTypes(member, checker), name, program)) {
        return true;
    }

    const owner = member.parent;
    const holder = owner.parent;
    return ts.isObjectLiteralExpression(owner) && IsOpen(checker.getContextualType(owner))
        && ts.isPropertyAssignment(holder) && ts.isIdentifier(holder.name)
        && IsFixedByContract(holder.name.text, holder, program);
}

/**
 * Whether React dictates the name of the member: an interface or type literal of a file with JSX declares it, and it is
 * the name of the key, the reference, the children or an event that React gives each element.
 */
function IsDictatedByReact(name: string, member: ts.Node, program: ts.Program): boolean {
    const owner = member.parent;

    if (!(ts.isInterfaceDeclaration(owner) || ts.isTypeLiteralNode(owner))
        || !member.getSourceFile().fileName.endsWith(ts.Extension.Tsx)) {
        return false;
    }

    const checker = program.getTypeChecker();
    const element = checker.getJsxIntrinsicTagNamesAt(member).find(tag => tag.name === _plainElement);
    const properties = element && checker.getTypeOfSymbolAtLocation(element, member);
    const declarations = properties?.getProperty(name)?.declarations ?? [];
    return declarations.some(declaration => ts.isInterfaceDeclaration(declaration.parent)
        && _reactInterfaces.includes(declaration.parent.name.text) && IsOutsideApi(declaration, program));
}

/** Whether the code calls a React hook. */
function CallsHook(code: ts.Node): boolean {
    return (ts.isCallExpression(code) && ts.isIdentifier(code.expression) && _calledHookName.test(code.expression.text))
        || ts.forEachChild(code, CallsHook) === true;
}

/** Whether the name is that of a React hook: a function that calls a hook and so has to be named as one. */
function IsHook(name: string, declaration: ts.Node): boolean {
    return _hookName.test(name) && ts.isFunctionDeclaration(declaration) && declaration.body !== undefined
        && CallsHook(declaration.body);
}

/** Whether the name is one that the rule checks: no outside API declares or fixes it and React does not dictate it. */
function IsOwnName(name: ts.Node, program: ts.Program): boolean {
    const text = ts.isIdentifier(name) || ts.isPrivateIdentifier(name) || ts.isStringLiteral(name) ? name.text : null;
    return !IsOutsideApi(name, program) && (text === null || !(IsFixedByContract(text, name.parent, program)
        || IsDictatedByReact(text, name.parent, program) || IsHook(text, name.parent)));
}

/** The declaration of a variable or parameter that the binding element destructures into. */
function RootOf(element: ts.BindingElement): ts.Node {
    let node: ts.Node = element.parent;

    while (ts.isBindingElement(node) || ts.isObjectBindingPattern(node) || ts.isArrayBindingPattern(node)) {
        node = node.parent;
    }

    return node;
}

/** Whether the declaration may give a single letter as its name: a counter of a for loop or an arrow parameter. */
function AllowsSingleLetter(declaration: ts.Node): boolean {
    const root = ts.isBindingElement(declaration) ? RootOf(declaration) : declaration;

    if (ts.isParameter(root)) {
        return ts.isArrowFunction(root.parent);
    }

    const statement = root.parent.parent;
    return ts.isVariableDeclaration(root) && ts.isForStatement(statement) && statement.initializer === root.parent;
}

/** Whether the rule checks the name for a single letter: it is its own and its declaration allows no single letter. */
function BansSingleLetter(name: ts.Node, program: ts.Program): boolean {
    return IsOwnName(name, program) && !AllowsSingleLetter(name.parent);
}

/** The name that a default import, or an import or export under another name, gives, or null for another node. */
function AliasNameOf(node: ts.Node): ts.Identifier | null {
    if (ts.isImportClause(node)) {
        return node.name ?? null;
    }

    if (!(ts.isImportSpecifier(node) || ts.isExportSpecifier(node)) || node.propertyName === undefined) {
        return null;
    }

    return ts.isIdentifier(node.name) && node.name.text !== _defaultExport ? node.name : null;
}

/**
 * The kind of the name that an alias gives, which is the kind of the declaration that it names, by the flags of its
 * symbol. A variable that a module exports is a member, and a namespace takes the style of a namespace import.
 */
function AliasKind(flags: ts.SymbolFlags): NameKind {
    if ((flags & (ts.SymbolFlags.Class | ts.SymbolFlags.TypeAlias)) !== 0) {
        return "Types";
    }

    if ((flags & ts.SymbolFlags.Interface) !== 0) {
        return "Interfaces";
    }

    return (flags & (ts.SymbolFlags.Function | ts.SymbolFlags.Variable)) === 0 ? "LocalsParameters" : "Members";
}

/** Reports the alias when it does not match the style of the kind of what it names, or is a single letter. */
function CheckAlias(context: Rule.RuleContext, settings: FileSettings, abbreviation: string, name: ts.Identifier,
    checker: ts.TypeChecker): void {
    const alias = checker.getSymbolAtLocation(name);
    const flags = alias === undefined ? ts.SymbolFlags.None : checker.getAliasedSymbol(alias).flags;
    const key = _kinds[AliasKind(flags)].Key;

    if (!MatchesStyle(name.text, settings.Lookup(key, _styles), abbreviation)) {
        ReportAt(context, name, `The alias ${name.text} does not match the style that ${key} gives what it names.`);
    }

    if (new RegExp(_singleLetter, "u").test(name.text)) {
        ReportAt(context, name, `The alias ${name.text} is a single letter, which only loop counters, arrow function `
        + "parameters and type parameters may be.");
    }
}

/** Reports each default import and each import or export under another name that its style does not allow. */
function CheckAliases(context: Rule.RuleContext, settings: FileSettings, abbreviation: string, program: ts.Program,
    file: ts.SourceFile): void {
    const checker = program.getTypeChecker();
    VisitAll(file, node => {
        const name = AliasNameOf(node);

        if (name !== null && !IsOutsideApi(name, program)) {
            CheckAlias(context, settings, abbreviation, name, checker);
        }
    });
}

/**
 * Creates the setting rule that checks each declared name against the naming style of its kind with naming-convention
 * of typescript-eslint, and each alias itself. It skips the names that an outside API declares or fixes and those that
 * React dictates, and allows a single letter only for a loop counter, an arrow function parameter or a type parameter.
 * The abbreviation is the regular expression of an abbreviation in the wrong case, which no name may hold.
 */
export function CreateNamingRule(abbreviation: string): ISettingRule {
    const namingConvention = RuleOf(TypeScriptPlugin.rules["naming-convention"]);
    const kinds = Object.values(_kinds);
    return {
        Name: "naming",
        Keys: kinds.map(kind => kind.Key),
        Meta: { ...namingConvention.meta, schema: [], defaultOptions: [] },

        /** Checks the names and the aliases of the file against the styles of its settings. */
        Create(context, settings) {
            const styled = kinds.flatMap(kind => {
                const style = settings.Lookup(kind.Key, _styles);
                return kind.Selections.map(selection => SelectorOf(selection, style, abbreviation));
            });
            return MergeListeners([
                RunRule(namingConvention, context, [...styled, ..._exemptions], KeepAtTsNode(context, IsOwnName)),
                RunRule(namingConvention, context, _singleLetterSelectors, KeepAtTsNode(context, BansSingleLetter)),
                ProgramListener(context, (file, program) => {
                    CheckAliases(context, settings, abbreviation, program, file);
                }),
            ]);
        },
    };
}