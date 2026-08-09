"""
Laboratorio 3 - Teoría de la Computación
Problema 1: De expresión regular (infix) a árbol sintáctico

El programa:
1. Lee expresiones regulares desde un archivo de texto.
2. Convierte cada expresión infix a postfix usando Shunting Yard.
3. Simplifica + y ?:
      R+  -> RR*
      R?  -> (ε|R)
4. Construye un árbol sintáctico a partir del postfix.
5. Genera una imagen PNG del árbol usando Graphviz.

Operadores soportados:
    |   unión
    *   Kleene
    +   una o más veces
    ?   cero o una vez
    .   concatenación explícita (también se agrega automáticamente)
    ( ) paréntesis

La concatenación puede escribirse de forma implícita:
    ab
    (a|b)c
    a(b|c)

También se acepta epsilon como: ε
"""

from dataclasses import dataclass
from pathlib import Path
import re
import sys

from graphviz import Digraph


# ============================================================
# 1. NODO DEL ÁRBOL
# ============================================================

@dataclass
class TreeNode:
    value: str
    left: "TreeNode | None" = None
    right: "TreeNode | None" = None
    node_id: int = 0


class NodeFactory:
    """Genera IDs únicos para los nodos de cada árbol."""

    def __init__(self):
        self.counter = 0

    def create(
        self,
        value: str,
        left: TreeNode | None = None,
        right: TreeNode | None = None,
    ) -> TreeNode:
        node = TreeNode(
            value=value,
            left=left,
            right=right,
            node_id=self.counter,
        )
        self.counter += 1
        return node


# ============================================================
# 2. TOKENIZACIÓN
# ============================================================

OPERATORS = {"|", ".", "*", "+", "?"}
BINARY_OPERATORS = {"|", "."}
UNARY_OPERATORS = {"*", "+", "?"}

PRECEDENCE = {
    "|": 1,
    ".": 2,
    "*": 3,
    "+": 3,
    "?": 3,
}

# Símbolos que pueden comenzar una expresión/unidad.
# Todo token que no sea operador/paréntesis se considera símbolo.
SPECIAL_SYMBOLS = {"ε"}


def normalize_expression(expression: str) -> str:
    """
    Limpia la expresión y permite algunas variantes comunes de epsilon.
    """
    expression = expression.strip()
    expression = expression.replace(" ", "")
    expression = expression.replace("ϵ", "ε")
    expression = expression.replace("epsilon", "ε")
    return expression


def tokenize(expression: str) -> list[str]:
    """
    Convierte la expresión en una lista de tokens.

    Ejemplo:
        (a|b)*abb
    ->
        ['(', 'a', '|', 'b', ')', '*', 'a', 'b', 'b']
    """
    expression = normalize_expression(expression)

    tokens = []
    i = 0

    while i < len(expression):
        char = expression[i]

        if char == "ε":
            tokens.append("ε")
            i += 1
            continue

        if char in "()|.*+?":
            tokens.append(char)
            i += 1
            continue

        # Permite nombres de símbolos de más de un carácter:
        # por ejemplo "id", "num", etc.
        if char.isalnum() or char == "_":
            j = i + 1

            while (
                j < len(expression)
                and (expression[j].isalnum() or expression[j] == "_")
            ):
                j += 1

            tokens.append(expression[i:j])
            i = j
            continue

        raise ValueError(
            f"Símbolo no reconocido: '{char}' en la expresión '{expression}'"
        )

    return tokens


# ============================================================
# 3. CONTEO DE OPERANDOS / CONCATENACIÓN IMPLÍCITA
# ============================================================

def is_operand(token: str) -> bool:
    return token not in OPERATORS and token not in {"(", ")"}


def can_end_unit(token: str) -> bool:
    """
    Indica si un token puede ser el final de una unidad:
        a
        ε
        )
        *
        +
        ?
    """
    return is_operand(token) or token in {")", "*", "+", "?"}


def can_start_unit(token: str) -> bool:
    """
    Indica si un token puede iniciar una unidad:
        a
        ε
        (
    """
    return is_operand(token) or token == "("


def add_implicit_concatenation(tokens: list[str]) -> list[str]:
    """
    Agrega '.' donde exista concatenación implícita.

    Ejemplo:
        ['a', 'b', '*', '(', 'c', '|', 'd', ')']
    ->
        ['a', '.', 'b', '*', '.', '(', 'c', '|', 'd', ')']
    """
    result = []

    for token in tokens:
        if result:
            previous = result[-1]

            if can_end_unit(previous) and can_start_unit(token):
                result.append(".")

        result.append(token)

    return result


# ============================================================
# 4. EXPANSIÓN DE + Y ?
# ============================================================

def expand_postfix_unary(postfix: list[str], operator: str) -> list[str]:
    """
    Esta función no se usa directamente; la expansión se realiza
    durante la conversión a postfix para conservar la estructura.
    """
    return postfix


# ============================================================
# 5. SHUNTING YARD: INFIX -> POSTFIX
# ============================================================

def infix_to_postfix(expression: str) -> tuple[list[str], list[str]]:
    """
    Convierte una expresión infix a postfix.

    Devuelve:
        (tokens_normalizados, postfix)

    Las extensiones se simplifican así:

        R+ -> RR*.
        R? -> εR|

    De esta forma, el árbol final solamente necesita:
        |, ., *
    además de los operandos.
    """
    tokens = tokenize(expression)
    tokens = add_implicit_concatenation(tokens)

    output: list[str] = []
    stack: list[str] = []

    # Para + y ?, necesitamos conocer el fragmento postfix
    # que representa su operando. Se puede hacer directamente
    # sobre el output porque ambos son operadores unarios.
    for token in tokens:

        # -------------------------
        # Operando
        # -------------------------
        if is_operand(token):
            output.append(token)
            continue

        # -------------------------
        # Paréntesis izquierdo
        # -------------------------
        if token == "(":
            stack.append(token)
            continue

        # -------------------------
        # Paréntesis derecho
        # -------------------------
        if token == ")":
            found_left_parenthesis = False

            while stack:
                top = stack.pop()

                if top == "(":
                    found_left_parenthesis = True
                    break

                output.append(top)

            if not found_left_parenthesis:
                raise ValueError("Paréntesis desbalanceados.")

            continue

        # -------------------------
        # Operadores unarios
        # -------------------------
        if token == "*":
            # Kleene es postfix y se aplica inmediatamente.
            output.append("*")
            continue

        if token == "+":
            # R+ = RR*
            #
            # Si output termina en R (ya sea un símbolo o el
            # resultado de un operador), duplicar los tokens del
            # subárbol requiere conocer su longitud.
            #
            # Por eso usamos una pila de fragmentos postfix.
            raise RuntimeError(
                "La expansión de + necesita la versión por fragmentos. "
                "Use infix_to_postfix_with_expansion()."
            )

        if token == "?":
            raise RuntimeError(
                "La expansión de ? necesita la versión por fragmentos. "
                "Use infix_to_postfix_with_expansion()."
            )

        # -------------------------
        # Operador binario
        # -------------------------
        if token in BINARY_OPERATORS:
            while (
                stack
                and stack[-1] != "("
                and PRECEDENCE[stack[-1]] >= PRECEDENCE[token]
            ):
                output.append(stack.pop())

            stack.append(token)
            continue

        raise ValueError(f"Token inesperado: {token}")

    while stack:
        top = stack.pop()

        if top in {"(", ")"}:
            raise ValueError("Paréntesis desbalanceados.")

        output.append(top)

    return tokens, output


def infix_to_postfix_with_expansion(expression: str) -> tuple[list[str], list[str]]:
    """
    Versión principal de Shunting Yard.

    Trabaja con fragmentos postfix. Cada elemento de fragments
    representa una subexpresión completa.

    Esto permite expandir correctamente:
        R+ -> R R* .
        R? -> ε R |

    Ejemplo:
        a+
    ->  a a * .

    Ejemplo:
        a?
    ->  ε a |
    """
    tokens = tokenize(expression)
    tokens = add_implicit_concatenation(tokens)

    output_fragments: list[list[str]] = []
    stack: list[str] = []

    def pop_operator():
        if not stack:
            raise ValueError("Falta un operador.")

        operator = stack.pop()

        if operator == "(":
            raise ValueError("Paréntesis desbalanceados.")

        if operator in BINARY_OPERATORS:
            if len(output_fragments) < 2:
                raise ValueError(
                    f"No hay suficientes operandos para '{operator}'."
                )

            right = output_fragments.pop()
            left = output_fragments.pop()

            output_fragments.append(left + right + [operator])

        elif operator == "*":
            if len(output_fragments) < 1:
                raise ValueError("No hay operando para '*'.")
            operand = output_fragments.pop()
            output_fragments.append(operand + ["*"])

        elif operator == "+":
            if len(output_fragments) < 1:
                raise ValueError("No hay operando para '+'.")
            operand = output_fragments.pop()

            # R+ = RR*
            output_fragments.append(
                operand + operand + ["*", "."]
            )

        elif operator == "?":
            if len(output_fragments) < 1:
                raise ValueError("No hay operando para '?'.")
            operand = output_fragments.pop()

            # R? = (ε|R)
            output_fragments.append(
                ["ε"] + operand + ["|"]
            )

        else:
            raise ValueError(f"Operador desconocido: {operator}")

    for token in tokens:

        if is_operand(token):
            output_fragments.append([token])
            continue

        if token == "(":
            stack.append(token)
            continue

        if token == ")":
            found_left = False

            while stack:
                if stack[-1] == "(":
                    stack.pop()
                    found_left = True
                    break

                pop_operator()

            if not found_left:
                raise ValueError("Paréntesis desbalanceados.")

            continue

        if token in OPERATORS:
            # '*' '+' y '?' son unarios/postfix.
            # Se procesan inmediatamente.
            if token in UNARY_OPERATORS:
                if token == "*":
                    pop_operator_after_push(stack, output_fragments, "*")
                elif token == "+":
                    pop_operator_after_push(stack, output_fragments, "+")
                elif token == "?":
                    pop_operator_after_push(stack, output_fragments, "?")
                continue

            # '|' y '.' son binarios.
            while (
                stack
                and stack[-1] != "("
                and PRECEDENCE[stack[-1]] >= PRECEDENCE[token]
            ):
                pop_operator()

            stack.append(token)
            continue

        raise ValueError(f"Token inesperado: {token}")

    while stack:
        if stack[-1] == "(":
            raise ValueError("Paréntesis desbalanceados.")
        pop_operator()

    if len(output_fragments) != 1:
        raise ValueError(
            "La expresión no pudo convertirse correctamente a postfix."
        )

    return tokens, output_fragments[0]


def pop_operator_after_push(
    stack: list[str],
    output_fragments: list[list[str]],
    operator: str,
):
    """
    Aplica inmediatamente un operador unario postfix.
    """
    if len(output_fragments) < 1:
        raise ValueError(f"No hay operando para '{operator}'.")

    operand = output_fragments.pop()

    if operator == "*":
        result = operand + ["*"]

    elif operator == "+":
        # R+ = RR*
        result = operand + operand + ["*", "."]

    elif operator == "?":
        # R? = εR|
        result = ["ε"] + operand + ["|"]

    else:
        raise ValueError(f"Operador unario desconocido: {operator}")

    output_fragments.append(result)


# ============================================================
# 6. CONSTRUCCIÓN DEL ÁRBOL
# ============================================================

def build_syntax_tree(postfix: list[str]) -> TreeNode:
    """
    Construye el árbol sintáctico a partir del postfix.

    Operadores:
        * -> unario
        . -> binario
        | -> binario
    """
    factory = NodeFactory()
    stack: list[TreeNode] = []

    for token in postfix:

        if is_operand(token):
            stack.append(factory.create(token))
            continue

        if token == "*":
            if len(stack) < 1:
                raise ValueError("Postfix inválido: falta operando para '*'.")
            child = stack.pop()
            stack.append(factory.create("*", left=child))
            continue

        if token in {".", "|"}:
            if len(stack) < 2:
                raise ValueError(
                    f"Postfix inválido: faltan operandos para '{token}'."
                )

            right = stack.pop()
            left = stack.pop()

            stack.append(
                factory.create(
                    token,
                    left=left,
                    right=right,
                )
            )
            continue

        raise ValueError(f"Token postfix desconocido: {token}")

    if len(stack) != 1:
        raise ValueError(
            "Postfix inválido: al terminar debe existir exactamente un árbol."
        )

    return stack[0]


# ============================================================
# 7. DIBUJAR ÁRBOL CON GRAPHVIZ
# ============================================================

def add_nodes_to_graph(
    graph: Digraph,
    node: TreeNode | None,
):
    """
    Agrega recursivamente nodos y conexiones al grafo.
    """
    if node is None:
        return

    graph.node(
        str(node.node_id),
        label=node.value,
        shape="circle",
    )

    if node.left is not None:
        graph.edge(
            str(node.node_id),
            str(node.left.node_id),
        )
        add_nodes_to_graph(graph, node.left)

    if node.right is not None:
        graph.edge(
            str(node.node_id),
            str(node.right.node_id),
        )
        add_nodes_to_graph(graph, node.right)


def render_tree(
    root: TreeNode,
    output_path: Path,
    expression: str,
):
    """
    Genera un PNG usando Graphviz.

    output_path se proporciona sin extensión; Graphviz agregará .png.
    """
    graph = Digraph(
        name="SyntaxTree",
        format="png",
    )

    graph.attr(
        rankdir="TB",
        label=f"Árbol sintáctico: {expression}",
        labelloc="t",
        fontsize="18",
    )

    graph.attr(
        "node",
        fontname="Arial",
        fontsize="14",
    )

    graph.attr(
        "edge",
        arrowsize="0.7",
    )

    add_nodes_to_graph(graph, root)

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    graph.render(
        filename=str(output_path),
        cleanup=True,
    )


# ============================================================
# 8. PROCESAR ARCHIVO
# ============================================================

def process_file(
    input_file: str,
    output_dir: str = "salidas",
):
    """
    Lee cada línea del archivo y procesa una expresión.
    """
    input_path = Path(input_file)
    output_path = Path(output_dir)

    if not input_path.exists():
        raise FileNotFoundError(
            f"No existe el archivo: {input_path}"
        )

    output_path.mkdir(
        parents=True,
        exist_ok=True,
    )

    expressions = input_path.read_text(
        encoding="utf-8"
    ).splitlines()

    valid_count = 0

    for line_number, original_line in enumerate(
        expressions,
        start=1,
    ):
        expression = original_line.strip()

        # Ignorar líneas vacías.
        if not expression:
            continue

        # Permitir comentarios en el archivo.
        if expression.startswith("#"):
            continue

        print("\n" + "=" * 70)
        print(f"Expresión #{line_number}")
        print("=" * 70)
        print(f"Infix original : {expression}")

        try:
            tokens, postfix = infix_to_postfix_with_expansion(
                expression
            )

            print(
                "Tokens         : "
                + " ".join(tokens)
            )

            print(
                "Postfix        : "
                + " ".join(postfix)
            )

            root = build_syntax_tree(postfix)

            output_base = output_path / f"arbol_{valid_count + 1}"

            render_tree(
                root=root,
                output_path=output_base,
                expression=expression,
            )

            print(
                "Árbol generado : "
                f"{output_base}.png"
            )

            valid_count += 1

        except Exception as error:
            print(
                f"ERROR en la línea {line_number}: {error}"
            )

    print("\n" + "=" * 70)
    print(
        f"Proceso terminado. Expresiones procesadas correctamente: "
        f"{valid_count}"
    )
    print(
        f"Revisa la carpeta: {output_path.resolve()}"
    )
    print("=" * 70)


# ============================================================
# 9. PROGRAMA PRINCIPAL
# ============================================================

def main():
    """
    Uso:
        python ejercicio1.py
        python ejercicio1.py expresiones.txt
        python ejercicio1.py expresiones.txt salidas
    """

    input_file = (
        sys.argv[1]
        if len(sys.argv) >= 2
        else "expresiones.txt"
    )

    output_dir = (
        sys.argv[2]
        if len(sys.argv) >= 3
        else "salidas"
    )

    try:
        process_file(
            input_file=input_file,
            output_dir=output_dir,
        )

    except Exception as error:
        print(f"\nError: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()