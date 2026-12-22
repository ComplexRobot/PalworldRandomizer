import type { Linter } from "eslint";
import { jsdoc } from "eslint-plugin-jsdoc";

/**
 * The declarations that need a documentation comment in the replaced files beside classes and named functions:
 * interfaces, type aliases, functions declared without a body, the members of classes but static blocks and the members
 * of interfaces.
 */
export const DocumentedInReplacedFiles: readonly string[] = ["TSInterfaceDeclaration", "TSTypeAliasDeclaration",
    "TSDeclareFunction", "ClassBody > :not(StaticBlock)", "TSInterfaceBody > *"];

/** The selector of an object type that only picks members of a union, whose own declarations document its members. */
const _pickingType = "TSTypeReference[typeName.name=/^(?:Extract|Exclude)$/] TSTypeLiteral";

/**
 * The declarations that need a documentation comment beside classes and named functions: those of the replaced files,
 * functions bound to a variable, the methods and accessors of object literals and the members of the object types in a
 * type alias.
 */
export const DocumentedDeclarations: readonly string[] = [
    ...DocumentedInReplacedFiles,
    "VariableDeclarator > :matches(ArrowFunctionExpression, FunctionExpression)",
    "ObjectExpression > Property:matches([method=true], [kind=/^[gs]et$/])",
    `TSTypeAliasDeclaration TSTypeLiteral:not(${_pickingType}) > *`,
];

/**
 * The configuration of eslint-plugin-jsdoc that fails a class, a named function or one of the declarations in the files
 * without a documentation comment and summary.
 */
export function DocumentationConfig(files: readonly string[], declarations: readonly string[]): Linter.Config {
    return jsdoc({
        files: [...files],
        rules: {
            "jsdoc/check-alignment": "error",
            "jsdoc/require-description": ["error", { contexts: ["any"] }],
            "jsdoc/require-jsdoc": ["error", {
                publicOnly: false,
                exemptEmptyConstructors: false,
                require: { ClassDeclaration: true, FunctionDeclaration: true },
                contexts: [...declarations],
            }],
        },
    });
}