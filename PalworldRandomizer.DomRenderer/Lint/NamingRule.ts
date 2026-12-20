import Path from "node:path";
import type { Rule } from "eslint";
import ts from "typescript";
import type { FileSettings, ISettingRule } from "./FileSettings.ts";
import { InDeclareBlock, ProgramOf, ReportAt, SourceFileOf, VisitAll } from "./TypedRules.ts";

/** A naming style of the .NET naming rules, as a naming key of `.editorconfig` gives it. */
type NamingStyle = "pascal_case" | "camel_case" | "underscore_camel_case" | "begins_with_i";

/** A kind of name, which one naming key gives a style. */
type NameKind = "Types" | "Interfaces" | "Members" | "PrivateFields" | "LocalsParameters";

/** The naming style of each kind of name, as the naming keys of one file give them. */
type NamingStyles = Readonly<Record<NameKind, NamingStyle>>;

/** A declared name that the naming rule checks. */
interface ICheckedName {
    /** The node of the name. */
    readonly Node: ts.Identifier | ts.PrivateIdentifier;

    /** What the name declares, as the message of a wrong name says it. */
    readonly Description: string;

    /** The kind of the name, which gives its naming style. */
    readonly Kind: NameKind;

    /** Whether a single letter is allowed as the name. */
    readonly SingleLetter: boolean;
}

/** The type checker of a program, with the files of the program that stand in for outside APIs. */
interface INamingProgram {
    /** The type checker of the program. */
    readonly Checker: ts.TypeChecker;

    /** The hand-written declaration files that stand in for outside APIs, whose names the naming rule skips. */
    readonly StandIns: ReadonlySet<ts.SourceFile>;
}

/** The naming styles that the naming keys may give. */
const _namingStyles: readonly NamingStyle[] = ["pascal_case", "camel_case", "underscore_camel_case", "begins_with_i"];

/** The kinds of names. */
const _nameKinds: readonly NameKind[] = ["Types", "Interfaces", "Members", "PrivateFields", "LocalsParameters"];

/** The folder that packages install into, whose declaration files declare outside APIs. */
const _packageFolder = "node_modules";

/** The name that an export under another name takes to be the default export, which the language fixes. */
const _defaultExport = "default";

/** The naming key that gives the style of the kind of name. */
function KeyOf(kind: NameKind): string {
    switch (kind) {
        case "Types":
            return "palworld_ts_naming_types";
        case "Interfaces":
            return "palworld_ts_naming_interfaces";
        case "Members":
            return "palworld_ts_naming_members";
        case "PrivateFields":
            return "palworld_ts_naming_private_fields";
        case "LocalsParameters":
            return "palworld_ts_naming_locals_parameters";
    }
}

/** Whether the name matches the naming style. */
function Matches(name: string, style: NamingStyle): boolean {
    switch (style) {
        case "pascal_case":
            return /^[A-Z][A-Za-z0-9]*$/.test(name);
        case "camel_case":
            return /^[a-z][A-Za-z0-9]*$/.test(name);
        case "underscore_camel_case":
            return /^_[a-z][A-Za-z0-9]*$/.test(name);
        case "begins_with_i":
            return /^I[A-Z][A-Za-z0-9]*$/.test(name);
    }
}

/** Reads the naming style of each kind of name from the settings of one file. */
function ReadStyles(settings: FileSettings): NamingStyles {
    const read = (kind: NameKind): NamingStyle => settings.Choice(KeyOf(kind), _namingStyles);
    return {
        Types: read("Types"),
        Interfaces: read("Interfaces"),
        Members: read("Members"),
        PrivateFields: read("PrivateFields"),
        LocalsParameters: read("LocalsParameters"),
    };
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

/** Whether the node declares an outside API: in a declare block, a declaration file of a package or a stand-in. */
function IsOutsideApi(node: ts.Node, naming: INamingProgram): boolean {
    const file = node.getSourceFile();
    return InDeclareBlock(node) || naming.StandIns.has(file)
        || (file.isDeclarationFile && file.fileName.split("/").includes(_packageFolder));
}

/** Whether the declarations are not empty and each of them declares an outside API. */
function AreOutsideApis(declarations: readonly ts.Node[], naming: INamingProgram): boolean {
    return declarations.length > 0 && declarations.every(declaration => IsOutsideApi(declaration, naming));
}

/** Whether an outside API declares the type, by its alias or by its own declarations. */
function IsOutsideType(type: ts.Type, naming: INamingProgram): boolean {
    return AreOutsideApis([...type.aliasSymbol?.declarations ?? [], ...type.getSymbol()?.declarations ?? []], naming);
}

/** Whether one of the types, or one of their parts, declares the name as an outside API. */
function IsFixedOutside(types: readonly ts.Type[], name: string, naming: INamingProgram): boolean {
    const checker = naming.Checker;
    return types.flatMap(PartsOf).some(type => {
        const property = checker.getPropertyOfType(type, name);

        if (property === undefined) {
            return checker.getIndexInfosOfType(type).some(info => info.declaration === undefined
                ? IsOutsideType(type, naming)
                : IsOutsideApi(info.declaration, naming));
        }

        return AreOutsideApis(property.declarations ?? [], naming);
    });
}

/** Whether the type, as the context of an object literal, gives its members no names: it is missing, unknown or any. */
function IsOpen(type: ts.Type | undefined): boolean {
    return type === undefined || (type.flags & (ts.TypeFlags.Unknown | ts.TypeFlags.Any)) !== 0;
}

/** Whether an outside API fixes the name of the member, directly or as part of a value it fixes the name of. */
function IsFixedByContract(name: string, member: ts.Node, naming: INamingProgram): boolean {
    if (IsFixedOutside(ContractTypes(member, naming.Checker), name, naming)) {
        return true;
    }

    const owner = member.parent;
    const holder = owner.parent;
    return ts.isObjectLiteralExpression(owner) && IsOpen(naming.Checker.getContextualType(owner))
        && ts.isPropertyAssignment(holder) && ts.isIdentifier(holder.name)
        && IsFixedByContract(holder.name.text, holder, naming);
}

/** The declaration of a variable or parameter that the binding element destructures into. */
function RootOf(element: ts.BindingElement): ts.Node {
    let node: ts.Node = element.parent;

    while (ts.isBindingElement(node) || ts.isObjectBindingPattern(node) || ts.isArrayBindingPattern(node)) {
        node = node.parent;
    }

    return node;
}

/** The kind and description of a variable, or of a binding element that destructures into the variable. */
function VariableName(name: ts.Identifier, variable: ts.VariableDeclaration): ICheckedName {
    const statement = variable.parent.parent;
    const loopCounter = ts.isForStatement(statement) && statement.initializer === variable.parent;

    if (!ts.isVariableStatement(statement) || !ts.isSourceFile(statement.parent)) {
        return { Node: name, Description: "local variable", Kind: "LocalsParameters", SingleLetter: loopCounter };
    }

    return (ts.getCombinedModifierFlags(variable) & ts.ModifierFlags.Export) === 0
        ? { Node: name, Description: "module variable", Kind: "PrivateFields", SingleLetter: false }
        : { Node: name, Description: "exported module variable", Kind: "Members", SingleLetter: false };
}

/** The kind and description of a parameter, or of a binding element that destructures into the parameter. */
function ParameterName(name: ts.Identifier, parameter: ts.ParameterDeclaration): ICheckedName {
    if (ts.isParameterPropertyDeclaration(parameter, parameter.parent)) {
        return (ts.getCombinedModifierFlags(parameter) & ts.ModifierFlags.Private) === 0
            ? { Node: name, Description: "parameter property", Kind: "Members", SingleLetter: false }
            : { Node: name, Description: "private parameter property", Kind: "PrivateFields", SingleLetter: false };
    }

    const arrow = ts.isArrowFunction(parameter.parent);
    return { Node: name, Description: "parameter", Kind: "LocalsParameters", SingleLetter: arrow };
}

/** The kind and description of the name that a default import, or an import or export under another name, gives. */
function AliasName(name: ts.Identifier, description: string, checker: ts.TypeChecker): ICheckedName {
    const alias = checker.getSymbolAtLocation(name);
    const flags = alias === undefined ? ts.SymbolFlags.None : checker.getAliasedSymbol(alias).flags;
    return { Node: name, Description: description, Kind: AliasKind(flags), SingleLetter: false };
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

/** The kind and description of a member of a class, an interface, a type literal or an object literal. */
function MemberName(name: ts.Identifier | ts.PrivateIdentifier, member: ts.Node,
    naming: INamingProgram): ICheckedName | null {
    if (ts.isIdentifier(name) && IsFixedByContract(name.text, member, naming)) {
        return null;
    }

    return FieldName(name, member);
}

/** The kind and description of a member that is a field when it is a property of a class, and a member otherwise. */
function FieldName(name: ts.Identifier | ts.PrivateIdentifier, member: ts.Node): ICheckedName {
    const field = ts.isPropertyDeclaration(member);
    const isPrivate = ts.isPrivateIdentifier(name) || (ts.canHaveModifiers(member)
        && (ts.getModifiers(member) ?? []).some(modifier => modifier.kind === ts.SyntaxKind.PrivateKeyword));
    return field && isPrivate
        ? { Node: name, Description: "private field", Kind: "PrivateFields", SingleLetter: false }
        : { Node: name, Description: "member", Kind: "Members", SingleLetter: false };
}

/** The declared name that the identifier is, or null when it declares nothing that the naming rule checks. */
function DeclaredName(name: ts.Identifier | ts.PrivateIdentifier, naming: INamingProgram): ICheckedName | null {
    const declaration = name.parent;

    if (!("name" in declaration) || declaration.name !== name || IsOutsideApi(declaration, naming)) {
        return null;
    }

    if (ts.isClassLike(declaration) || ts.isTypeAliasDeclaration(declaration)) {
        return { Node: name, Description: "class or type alias", Kind: "Types", SingleLetter: false };
    }

    if (ts.isTypeParameterDeclaration(declaration)) {
        return { Node: name, Description: "type parameter", Kind: "Types", SingleLetter: true };
    }

    if (ts.isInterfaceDeclaration(declaration)) {
        return { Node: name, Description: "interface", Kind: "Interfaces", SingleLetter: false };
    }

    if (ts.isFunctionDeclaration(declaration) || ts.isFunctionExpression(declaration)) {
        return { Node: name, Description: "function", Kind: "Members", SingleLetter: false };
    }

    return ts.isIdentifier(name) ? BindingName(name, declaration, naming) : MemberName(name, declaration, naming);
}

/** The declared name of an identifier that names a variable, a parameter, an import, an export or a member. */
function BindingName(name: ts.Identifier, declaration: ts.Node, naming: INamingProgram): ICheckedName | null {
    const root = ts.isBindingElement(declaration) ? RootOf(declaration) : declaration;

    if (ts.isVariableDeclaration(root)) {
        return VariableName(name, root);
    }

    if (ts.isParameter(root)) {
        return ParameterName(name, root);
    }

    if (ts.isNamespaceImport(declaration)) {
        return { Node: name, Description: "namespace import", Kind: "LocalsParameters", SingleLetter: false };
    }

    if (ts.isImportClause(declaration)) {
        return AliasName(name, "default import", naming.Checker);
    }

    if (ts.isImportSpecifier(declaration) || ts.isExportSpecifier(declaration)) {
        return declaration.propertyName === undefined || name.text === _defaultExport
            ? null
            : AliasName(name, "renamed import or export", naming.Checker);
    }

    return ts.isClassElement(declaration) || ts.isTypeElement(declaration) || ts.isObjectLiteralElementLike(declaration)
        ? MemberName(name, declaration, naming)
        : null;
}

/** Reports the declared name when it does not match the style of its kind or is a single letter where none may be. */
function CheckName(context: Rule.RuleContext, styles: NamingStyles, declared: ICheckedName): void {
    const text = declared.Node.text.replace(/^#/, "");
    const style = styles[declared.Kind];

    if (!Matches(text, style)) {
        ReportAt(context, declared.Node, `The ${declared.Description} ${text} does not match ${style}, the style that `
        + `${KeyOf(declared.Kind)} gives it.`);
    }

    if (!declared.SingleLetter && text.replace(/^_/, "").length === 1) {
        ReportAt(context, declared.Node, `The ${declared.Description} ${text} is a single letter, which only loop `
        + "counters, arrow function parameters and type parameters may be.");
    }
}

/** The files of the program at the paths of the stand-ins, each of which must be a declaration file of the program. */
function StandInsIn(program: ts.Program, folder: string, standIns: readonly string[]): ReadonlySet<ts.SourceFile> {
    return new Set(standIns.map(standIn => {
        const file = program.getSourceFile(Path.resolve(folder, standIn));

        if (file?.isDeclarationFile !== true) {
            throw new Error(`The stand-in ${standIn} is not a declaration file of the program. List only hand-written `
                + "declaration files that stand in for outside APIs.");
        }

        return file;
    }));
}

/**
 * Creates the setting rule that checks each declared name against the naming style of its kind, and skips the names
 * of the stand-ins, given as paths relative to the folder.
 */
export function CreateNamingRule(folder: string, standIns: readonly string[]): ISettingRule {
    return {
        Name: "naming",
        Keys: _nameKinds.map(KeyOf),
        Meta: { type: "suggestion", schema: [] },
        Create: (context, settings) => {
            const styles = ReadStyles(settings);
            return {
                Program: () => {
                    const program = ProgramOf(context);
                    const naming: INamingProgram = {
                        Checker: program.getTypeChecker(),
                        StandIns: StandInsIn(program, folder, standIns),
                    };
                    VisitAll(SourceFileOf(context, program), node => {
                        const declared = ts.isIdentifier(node) || ts.isPrivateIdentifier(node)
                            ? DeclaredName(node, naming)
                            : null;

                        if (declared !== null) {
                            CheckName(context, styles, declared);
                        }
                    });
                },
            };
        },
    };
}