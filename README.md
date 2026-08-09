# Laboratorio 3 - Problema 1

## Requisitos

- Python 3.10 o superior
- Librería Python `graphviz`
- Programa Graphviz instalado en el sistema

## Instalación

```bash
pip install graphviz
```

En Windows también hay que instalar Graphviz desde su página oficial y asegurarse
de que el ejecutable `dot` esté agregado al PATH.

## Archivos

- `ejercicio1.py`: programa principal.
- `expresiones.txt`: expresiones regulares del laboratorio.
- `salidas/`: carpeta donde se generan los árboles PNG.

## Ejecución

```bash
python ejercicio1.py
```

También se puede indicar el archivo de entrada:

```bash
python ejercicio1.py expresiones.txt
```

O indicar archivo de entrada y carpeta de salida:

```bash
python ejercicio1.py expresiones.txt salidas
```

## Qué muestra

Para cada expresión se imprime:

1. Expresión infix original.
2. Tokens utilizados.
3. Expresión postfix.
4. Archivo PNG generado con el árbol sintáctico.

Las extensiones se simplifican de esta forma:


Video de demostración: https://youtu.be/tLfEbsIHwfo

- `R+` se transforma en `RR*.`.
- `R?` se transforma en `εR|`.

Esto permite que el árbol final utilice únicamente `|`, `.`, `*` y operandos.
