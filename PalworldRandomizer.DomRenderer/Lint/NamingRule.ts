import type { Rule } from "eslint";
import ts from "typescript";
import type { FileSettings, ISettingRule } from "./FileSettings.ts";
import { IsAmbient, ProgramOf, ReportAt, SourceFileOf, VisitAll } from "./TypedRules.ts";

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

/** The naming styles that the naming keys may give. */
const _namingStyles: readonly NamingStyle[] = ["pascal_case", "camel_case", "underscore_camel_case", "begins_with_i"];

/** The kinds of names. */
const _nameKinds: readonly NameKind[] = ["Types", "Interfaces", "Members", "PrivateFields", "LocalsParameters"];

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

/** Whether the type was declared outside the program, by its alias or by its own declarations. */
function IsAmbientType(type: ts.Type): boolean {
    const declarations = [...type.aliasSymbol?.declarations ?? [], ...type.getSymbol()?.declarations ?? []];
    return declarations.length > 0 && declarations.every(IsAmbient);
}

/** Whether one of the types, or one of their parts, declares the name outside the program, as an outside API does. */
function IsFixedOutside(types: readonly ts.Type[], name: string, checker: ts.TypeChecker): boolean {
    return types.flatMap(PartsOf).some(type => {
        const property = checker.getPropertyOfType(type, name);

        if (property === undefined) {
            return checker.getIndexInfosOfType(type).some(info =>
                info.declaration === undefined ? IsAmbientType(type) : IsAmbient(info.declaration));
        }

        const declarations = property.declarations ?? [];
        return declarations.length > 0 && declarations.every(IsAmbient);
    });
}

/** Whether the type, as the context of an object literal, gives its members no names: it is missing, unknown or any. */
function IsOpen(type: ts.Type | undefined): boolean {
    return type === undefined || (type.flags & (ts.TypeFlags.Unknown | ts.TypeFlags.Any)) !== 0;
}

/** Whether an outside API fixes the name of the member, directly or as part of a value it fixes the name of. */
function IsFixedByContract(name: string, member: ts.Node, checker: ts.TypeChecker): boolean {
    if (IsFixedOutside(ContractTypes(member, checker), name, checker)) {
        return true;
    }

    const owner = member.parent;
    const holder = owner.parent;
    return ts.isObjectLiteralExpression(owner) && IsOpen(checker.getContextualType(owner))
        && ts.isPropertyAssignment(holder) && ts.isIdentifier(holder.name)
        && IsFixedByContract(holder.name.text, holder, checker);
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

/** The kind and description of the name that an import specifier or export specifier gives under another name. */
function AliasName(name: ts.Identifier, checker: ts.TypeChecker): ICheckedName {
    const alias = checker.getSymbolAtLocation(name);
    const flags = alias === undefined ? ts.SymbolFlags.None : checker.getAliasedSymbol(alias).flags;
    return { Node: name, Description: "renamed import or export", Kind: AliasKind(flags), SingleLetter: false };
}

/** The kind of name that an import or export under another name has, by the flags of the symbol that it names. */
function AliasKind(flags: ts.SymbolFlags): NameKind {
    if ((flags & (ts.SymbolFlags.Class | ts.SymbolFlags.TypeAlias)) !== 0) {
        return "Types";
    }

    if ((flags & ts.SymbolFlags.Interface) !== 0) {
        return "Interfaces";
    }

    return (flags & ts.SymbolFlags.Function) === 0 ? "LocalsParameters" : "Members";
}

/** The kind and description of a member of a class, an interface, a type literal or an object literal. */
function MemberName(name: ts.Identifier | ts.PrivateIdentifier, member: ts.Node,
    checker: ts.TypeChecker): ICheckedName | null {
    if (ts.isIdentifier(name) && IsFixedByContract(name.text, member, checker)) {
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
function DeclaredName(name: ts.Identifier | ts.PrivateIdentifier, checker: ts.TypeChecker): ICheckedName | null {
    const declaration = name.parent;

    if (!("name" in declaration) || declaration.name !== name || IsAmbient(declaration)) {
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

    return ts.isIdentifier(name) ? BindingName(name, declaration, checker) : MemberName(name, declaration, checker);
}

/** The declared name of an identifier that names a variable, a parameter, an import or a member. */
function BindingName(name: ts.Identifier, declaration: ts.Node, checker: ts.TypeChecker): ICheckedName | null {
    const root = ts.isBindingElement(declaration) ? RootOf(declaration) : declaration;

    if (ts.isVariableDeclaration(root)) {
        return VariableName(name, root);
    }

    if (ts.isParameter(root)) {
        return ParameterName(name, root);
    }

    if (ts.isImportClause(declaration) || ts.isNamespaceImport(declaration)) {
        return { Node: name, Description: "import", Kind: "LocalsParameters", SingleLetter: false };
    }

    if (ts.isImportSpecifier(declaration) || ts.isExportSpecifier(declaration)) {
        return declaration.propertyName === undefined ? null : AliasName(name, checker);
    }

    return ts.isClassElement(declaration) || ts.isTypeElement(declaration) || ts.isObjectLiteralElementLike(declaration)
        ? MemberName(name, declaration, checker)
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

/** Creates the setting rule that checks each declared name against the naming style of its kind. */
export function CreateNamingRule(): ISettingRule {
    return {
        Name: "naming",
        Keys: _nameKinds.map(KeyOf),
        Meta: { type: "suggestion", schema: [] },
        Create: (context, settings) => {
            const styles = ReadStyles(settings);
            return {
                Program: () => {
                    const program = ProgramOf(context);
                    const checker = program.getTypeChecker();
                    VisitAll(SourceFileOf(context, program), node => {
                        const declared = ts.isIdentifier(node) || ts.isPrivateIdentifier(node)
                            ? DeclaredName(node, checker)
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