"""A small mutation tool: break one thing at a time in the lines a change touched, and see whether a test notices.

    from s07_mutants import changed_lines, mutants
    for m in mutants(source, lines): m.op, m.line, m.before, m.after, m.source

Five kinds of fault: a comparison flipped (< to <=, == to !=), a whole number moved by one (two mutants), a condition
negated (if x to if not x, and to or, True to False), a statement dropped (a call, a raise, a += line), and a return value replaced
by None. Text inside strings, SQL included, is never touched. Standard library only, Python 3.9 or later.
"""
import ast
import copy
import difflib
from collections import namedtuple

Mutant = namedtuple("Mutant", "op line before after source")
FLIP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq,
        ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is}
OPPOSITE = (ast.Eq, ast.NotEq, ast.In, ast.NotIn, ast.Is, ast.IsNot)     # flipping one of these already negates it


def changed_lines(old, new):
    """Line numbers in `new` that were added or changed."""
    out = set()
    for tag, _, _, a, b in difflib.SequenceMatcher(None, old.splitlines(), new.splitlines(), autojunk=False).get_opcodes():
        if tag in ("insert", "replace"):
            out.update(range(a + 1, b + 1))
    return out


def edits(node):
    """(kind, function that applies the fault to a copy of this node and returns the replacement)"""
    if isinstance(node, ast.Compare):
        for i, op in enumerate(node.ops):
            def flip(n, i=i, op=op):
                n.ops[i] = FLIP[type(op)]()
                return n
            yield "comparison", flip
    if isinstance(node, ast.Constant) and type(node.value) is int:
        for step in (1, -1):
            def move(n, step=step):
                n.value += step
                return n
            yield "constant", move
    if isinstance(node, ast.Constant) and type(node.value) is bool:
        yield "negation", lambda n: ast.copy_location(ast.Constant(not n.value), n)
    if isinstance(node, (ast.If, ast.While, ast.IfExp)):
        simple = isinstance(node.test, ast.Compare) and len(node.test.ops) == 1 and isinstance(node.test.ops[0], OPPOSITE)
        already = isinstance(node.test, ast.UnaryOp) and isinstance(node.test.op, ast.Not)
        if not (simple or already or isinstance(node.test, ast.Constant)):
            def negate(n):
                n.test = ast.copy_location(ast.UnaryOp(ast.Not(), n.test), n.test)
                return n
            yield "negation", negate
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        yield "negation", lambda n: n.operand
    if isinstance(node, ast.BoolOp):
        def swap(n):
            n.op = ast.Or() if isinstance(n.op, ast.And) else ast.And()
            return n
        yield "negation", swap
    if isinstance(node, (ast.Raise, ast.AugAssign)) or (isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)):
        yield "dropped statement", lambda n: ast.copy_location(ast.Pass(), n)
    if isinstance(node, ast.Return) and node.value is not None and not (
            isinstance(node.value, ast.Constant) and node.value.value is None):
        def none(n):
            n.value = ast.copy_location(ast.Constant(None), n.value)
            return n
        yield "return None", none


def own_line(node):
    """The line a fault belongs to: for an if or a while, the line of its condition."""
    return node.test.lineno if isinstance(node, (ast.If, ast.While, ast.IfExp)) else node.lineno


def mutants(source, lines):
    tree = ast.parse(source)
    nodes = list(ast.walk(tree))
    out, seen = [], {ast.unparse(tree)}
    for index, node in enumerate(nodes):
        if not hasattr(node, "lineno") or own_line(node) not in lines:
            continue
        for kind, apply in edits(node):
            fresh = copy.deepcopy(tree)
            target = list(ast.walk(fresh))[index]                 # same walk order, so the same node
            before = ast.unparse(target).splitlines()[0]
            new = apply(target)
            if new is not target:
                for parent in ast.walk(fresh):
                    for field, value in ast.iter_fields(parent):
                        if value is target:
                            setattr(parent, field, new)
                        elif isinstance(value, list) and any(v is target for v in value):
                            value[:] = [new if v is target else v for v in value]
            code = ast.unparse(fresh)
            if code not in seen:
                seen.add(code)
                out.append(Mutant(kind, own_line(node), before, ast.unparse(new).splitlines()[0], code))
    return out
