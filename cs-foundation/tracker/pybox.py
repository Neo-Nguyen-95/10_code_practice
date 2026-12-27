"""Run lesson Python safely and check it.

run_tests() runs the learner's code plus the lesson's test functions in a
separate Python process (isolated mode, empty temp folder, small environment,
time limit), so a mistake like an infinite loop cannot freeze the app.

check_smells() reads the code with `ast` (it never runs it) and reports simple
Clean Code smells chosen per exercise: long functions, many arguments, flag
arguments, short names, deep nesting, comments, magic numbers, and so on.
"""

from __future__ import annotations

import ast
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import tokenize
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

TIMEOUT_S = 3
PACKAGE_TIMEOUT_S = 10   # exercises with `packages:`, whose imports take longer (see also warm_up)
WARM_UP_TIMEOUT_S = 90
MAX_OUTPUT = 10_000
MARKER = "__PYBOX_RESULT__"

# Runs inside the child process. Tests see everything defined in solution.py.
HARNESS = r'''
import io, json, sys, traceback, types

MAX_OUTPUT = %(max_output)d


class CappedIO(io.StringIO):
    def write(self, text):
        room = MAX_OUTPUT - self.tell()
        return super().write(text[:max(room, 0)]) if room > 0 else len(text)


def last_line_in(tb, filename):
    for frame in reversed(traceback.extract_tb(tb)):
        if frame.filename.endswith(filename) and frame.line:
            return frame.line.strip()
    return ""


def describe(exc, filename):
    message = f"{type(exc).__name__}: {exc}" if str(exc) else type(exc).__name__
    line = last_line_in(exc.__traceback__, filename)
    return f"{message}  (at: {line})" if line else message


result = {"passed": [], "failed": [], "error": None}
out = CappedIO()
real_stdout = sys.stdout
sys.stdout = out
try:
    try:
        source = open("solution.py", encoding="utf-8").read()
        # A real module, so libraries that look names up in sys.modules (Pydantic, dataclasses) find them.
        module = sys.modules["solution"] = types.ModuleType("solution")
        namespace = vars(module)
        exec(compile(source, "solution.py", "exec"), namespace)
    except SyntaxError as exc:
        result["error"] = f"SyntaxError on line {exc.lineno}: {exc.msg}"
    except BaseException as exc:
        result["error"] = "Your code failed while loading: " + describe(exc, "solution.py")
    if result["error"] is None:
        tests = dict(namespace)
        tests["__name__"] = "tests"
        exec(compile(open("tests.py", encoding="utf-8").read(), "tests.py", "exec"), tests)
        for name, test in list(tests.items()):
            if name.startswith("test_") and callable(test) and name not in namespace:
                try:
                    test()
                    result["passed"].append(name)
                except AssertionError as exc:
                    line = last_line_in(exc.__traceback__, "tests.py")
                    detail = str(exc) or line
                    result["failed"].append([name, detail])
                except BaseException as exc:
                    result["failed"].append([name, describe(exc, "solution.py") ])
finally:
    sys.stdout = real_stdout
result["stdout"] = out.getvalue()
print("%(marker)s" + json.dumps(result))
''' % {"max_output": MAX_OUTPUT, "marker": MARKER}


@dataclass
class TestReport:
    passed: list[str] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)
    error: str | None = None
    stdout: str = ""

    @property
    def ok(self) -> bool:
        return self.error is None and not self.failed and bool(self.passed)

    @property
    def total(self) -> int:
        return len(self.passed) + len(self.failed)


def missing_packages(names: list[str]) -> list[str]:
    """The packages the app's Python can't import. The child process uses the same Python."""
    return [name for name in names if importlib.util.find_spec(name) is None]


@cache
def warm_up(names: tuple[str, ...]) -> None:
    """Import the packages once, outside the time limit of any exercise.

    In a newly installed environment, the first import of a big package such as pandas takes more
    than 10 seconds. After that it takes less than one."""
    with contextlib.suppress(subprocess.TimeoutExpired):
        subprocess.run([sys.executable, "-I", "-c", f"import {', '.join(names)}"],
                       capture_output=True, timeout=WARM_UP_TIMEOUT_S)


def run_tests(code: str, tests: str, timeout: float = TIMEOUT_S, timeout_message: str = "") -> TestReport:
    """Run every `test_*` function in `tests` against `code`.

    `timeout_message` replaces the default "infinite loop?" guess when the time runs out, for
    exercises whose tests are meant to stop a correct but slow solution."""
    with tempfile.TemporaryDirectory(prefix="pybox-") as tmp:
        folder = Path(tmp)
        (folder / "solution.py").write_text(code, encoding="utf-8")
        (folder / "tests.py").write_text(tests, encoding="utf-8")
        (folder / "harness.py").write_text(HARNESS, encoding="utf-8")
        env = {"PATH": os.environ.get("PATH", ""), "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            proc = subprocess.run([sys.executable, "-I", "harness.py"], cwd=folder, env=env,
                                  capture_output=True, text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return TestReport(error=f"Stopped after {timeout:g} s. {timeout_message or 'Is there an infinite loop?'}")
    for line in reversed(proc.stdout.splitlines()):
        if line.startswith(MARKER):
            data = json.loads(line[len(MARKER):])
            return TestReport(data["passed"], [tuple(f) for f in data["failed"]], data["error"], data["stdout"])
    stderr = proc.stderr.strip().splitlines()
    return TestReport(error="Python stopped unexpectedly: " + (stderr[-1] if stderr else f"exit code {proc.returncode}"))


# ---------------------------------------------------------------------------
# Smell checks (static, nothing is executed)
# ---------------------------------------------------------------------------

# rule name -> (needs a value?, description for the learner)
RULES = {
    "max_function_lines": (True, "Each function has at most {} lines of body"),
    "max_args": (True, "Each function takes at most {} arguments (not counting self)"),
    "no_flag_args": (False, "No boolean flag arguments"),
    "min_name_length": (True, "Names are at least {} characters (i, j, k, _ are fine as loop counters)"),
    "max_nesting": (True, "Blocks are nested at most {} deep inside a function"),
    "max_branches": (True, "Each function has at most {} if/elif/case branches"),
    "no_comments": (False, "No # comments: let the names explain"),
    "max_comments": (True, "At most {} # comments"),
    "no_magic_numbers": (False, "No unexplained numbers inside functions (use named constants)"),
    "no_encoded_names": (False, "No type encodings in names (str_name, lst_items, i_count, m_value…)"),
    "forbid": (True, "Do not use `{}`"),
    "require_docstring": (False, "Every public function and class has a docstring"),
    "min_functions": (True, "Split the work into at least {} functions"),
}
LOOP_NAMES = {"_", "i", "j", "k"}
# Type prefixes. Not "set_", "list_" or "n_": those are verbs or a common count idiom.
ENCODED = re.compile(r"^(str|int|float|bool|lst|dict|dct|arr|tpl|i|s|f|b|m|sz|obj)_[a-z]", re.I)
COMPOUND = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try, ast.Match)
FUNCTION = (ast.FunctionDef, ast.AsyncFunctionDef)


def parse_rule(text: str) -> tuple[str, str]:
    """'max_args 3' -> ('max_args', '3'). Raises ValueError for unknown or malformed rules."""
    name, _, value = text.strip().partition(" ")
    value = value.strip()
    if name not in RULES:
        raise ValueError(f"unknown check `{name}` (known: {', '.join(RULES)})")
    needs_value = RULES[name][0]
    if needs_value and not value:
        raise ValueError(f"check `{name}` needs a value")
    if needs_value and name != "forbid" and not value.isdigit():
        raise ValueError(f"check `{name}` needs a whole number")
    return name, value


def describe_rule(rule: tuple[str, str]) -> str:
    return RULES[rule[0]][1].format(rule[1])


def _functions(tree: ast.AST) -> list[ast.FunctionDef]:
    return [node for node in ast.walk(tree) if isinstance(node, FUNCTION)]


def _body_lines(func: ast.FunctionDef, source_lines: list[str]) -> int:
    first = func.body[0]
    start = first.lineno
    if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) \
            and isinstance(first.value.value, str):
        start = first.end_lineno + 1   # skip the docstring
    count = 0
    for line in source_lines[start - 1:func.end_lineno]:
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            count += 1
    return count


def _nesting(node: ast.AST, depth: int = 0) -> int:
    deepest = depth
    for child in ast.iter_child_nodes(node):
        if isinstance(child, FUNCTION + (ast.ClassDef, ast.Lambda)):
            continue
        deepest = max(deepest, _nesting(child, depth + isinstance(child, COMPOUND)))
    return deepest


def _arguments(func: ast.FunctionDef) -> list[ast.arg]:
    args = func.args
    every = args.posonlyargs + args.args + args.kwonlyargs
    every += [a for a in (args.vararg, args.kwarg) if a]
    return [a for a in every if a.arg not in ("self", "cls")]


def _flag_args(func: ast.FunctionDef) -> list[str]:
    args = func.args
    positional = args.posonlyargs + args.args
    defaults = dict(zip([a.arg for a in positional[len(positional) - len(args.defaults):]], args.defaults))
    defaults.update({a.arg: d for a, d in zip(args.kwonlyargs, args.kw_defaults) if d is not None})
    flags = []
    for arg in positional + args.kwonlyargs:
        annotated_bool = isinstance(arg.annotation, ast.Name) and arg.annotation.id == "bool"
        default = defaults.get(arg.arg)
        default_bool = isinstance(default, ast.Constant) and isinstance(default.value, bool)
        if annotated_bool or default_bool:
            flags.append(arg.arg)
    return flags


def _named_things(tree: ast.AST) -> list[tuple[str, int, bool]]:
    """(name, line, is_loop_variable) for functions, classes, arguments and assigned names."""
    loop_targets = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            for name in ast.walk(node.target):
                if isinstance(name, ast.Name):
                    loop_targets.add(id(name))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, FUNCTION + (ast.ClassDef,)):
            found.append((node.name, node.lineno, False))
        elif isinstance(node, ast.arg) and node.arg not in ("self", "cls"):
            found.append((node.arg, node.lineno, False))
        elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
            found.append((node.id, node.lineno, id(node) in loop_targets))
    return found


def _comments(code: str) -> list[int]:
    try:
        tokens = tokenize.generate_tokens(io.StringIO(code).readline)
        return [tok.start[0] for tok in tokens if tok.type == tokenize.COMMENT and not tok.string.startswith("#!")]
    except (tokenize.TokenError, SyntaxError):
        return []


def _is_number(node: ast.AST) -> bool:
    return isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) \
        and not isinstance(node.value, bool)


def _magic_numbers(tree: ast.AST) -> list[tuple[object, int]]:
    """Numbers written inside function bodies, except 0, 1, 2 and -1.

    Module-level constants (TAX_RATE = 0.2) and parameter defaults (retries=3)
    are named, so they are fine.
    """
    allowed = {0, 1, 2, -1}
    skip: set[int] = set()
    for func in _functions(tree):
        for default in func.args.defaults + [d for d in func.args.kw_defaults if d]:
            skip.update(id(n) for n in ast.walk(default))
    found = []
    for func in _functions(tree):
        for node in ast.walk(func):   # breadth-first: a minus sign comes before its number
            if id(node) in skip:
                continue
            value = None
            if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and _is_number(node.operand):
                value = -node.operand.value
                skip.add(id(node.operand))
            elif _is_number(node):
                value = node.value
            if value is not None:
                skip.add(id(node))   # nested functions are walked twice: report once
                if value not in allowed:
                    found.append((node.lineno, node.col_offset, value))
    unique, seen = [], set()
    for line, _, value in sorted(found):
        if (value, line) not in seen:
            seen.add((value, line))
            unique.append((value, line))
    return unique


def check_smells(code: str, rules: list[tuple[str, str]]) -> list[str]:
    """Readable problems found in `code` for the given rules. Empty list = clean."""
    try:
        tree = ast.parse(code)
    except SyntaxError as err:
        return [f"The code does not parse (line {err.lineno}): {err.msg}"]
    lines = code.splitlines()
    problems: list[str] = []
    for name, value in rules:
        limit = int(value) if value.isdigit() else 0
        if name == "max_function_lines":
            for func in _functions(tree):
                size = _body_lines(func, lines)
                if size > limit:
                    problems.append(f"`{func.name}` has {size} lines of body (max {limit}). Extract smaller functions.")
        elif name == "max_args":
            for func in _functions(tree):
                count = len(_arguments(func))
                if count > limit:
                    problems.append(f"`{func.name}` takes {count} arguments (max {limit}). "
                                    "Group related ones into an object.")
        elif name == "no_flag_args":
            for func in _functions(tree):
                for flag in _flag_args(func):
                    problems.append(f"`{func.name}` has a flag argument `{flag}`: "
                                    "it does two things. Split it into two functions.")
        elif name == "min_name_length":
            seen = set()
            for thing, line, is_loop in _named_things(tree):
                short = len(thing.strip("_")) < limit and not thing.startswith("__")
                if short and not (is_loop and thing in LOOP_NAMES) and thing not in seen:
                    seen.add(thing)
                    problems.append(f"Name `{thing}` (line {line}) is too short to say what it means.")
        elif name == "max_nesting":
            for func in _functions(tree):
                depth = _nesting(func)
                if depth > limit:
                    problems.append(f"`{func.name}` nests blocks {depth} deep (max {limit}). "
                                    "Return early or extract a function.")
        elif name == "max_branches":
            for func in _functions(tree):
                branches = sum(isinstance(node, (ast.If, ast.match_case)) for node in ast.walk(func))
                if branches > limit:
                    problems.append(f"`{func.name}` has {branches} if/elif/case branches (max {limit}). "
                                    "Look things up in a dict, or use polymorphism.")
        elif name in ("no_comments", "max_comments"):
            comment_lines = _comments(code)
            allowed = 0 if name == "no_comments" else limit
            if len(comment_lines) > allowed:
                where = ", ".join(map(str, comment_lines[:6]))
                problems.append(f"{len(comment_lines)} comment(s) on line(s) {where} (max {allowed}). "
                                "Can a better name say the same thing?")
        elif name == "no_magic_numbers":
            for number, line in _magic_numbers(tree):
                problems.append(f"Magic number `{number}` on line {line}. Give it a named constant.")
        elif name == "no_encoded_names":
            seen = set()
            for thing, line, _ in _named_things(tree):
                if ENCODED.match(thing) and thing not in seen:
                    seen.add(thing)
                    problems.append(f"Name `{thing}` (line {line}) encodes a type. Type hints do that job.")
        elif name == "forbid":
            for node in ast.walk(tree):
                hit = (isinstance(node, ast.Name) and node.id == value) \
                    or (value == "global" and isinstance(node, ast.Global)) \
                    or (isinstance(node, ast.Attribute) and node.attr == value)
                if hit:
                    problems.append(f"`{value}` is used on line {node.lineno}.")
                    break
        elif name == "require_docstring":
            for node in ast.walk(tree):
                if isinstance(node, FUNCTION + (ast.ClassDef,)) and not node.name.startswith("_") \
                        and ast.get_docstring(node) is None:
                    problems.append(f"`{node.name}` is public but has no docstring.")
        elif name == "min_functions":
            count = len(_functions(tree))
            if count < limit:
                problems.append(f"Only {count} function(s) (want at least {limit}). Each should do one thing.")
    return problems
