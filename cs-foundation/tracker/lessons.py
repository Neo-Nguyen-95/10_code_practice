"""Read interactive lessons from ../lessons/*.md.

A lesson is Markdown with front matter plus special fenced blocks
(quiz, sql-setup, sql-exercise, sql-sandbox, py-exercise, challenge, diagram). See ../lessons/README.md
for the format. Lessons in subfolders (like lessons/clean-code/) are read too; the
front matter `section:` says which page shows them.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pybox
import sqlbox

LESSONS_DIR = Path(__file__).resolve().parent.parent / "lessons"
SPECIAL = ("quiz", "sql-setup", "sql-exercise", "sql-sandbox", "py-exercise", "challenge", "diagram")
FENCE = re.compile(r"^```(" + "|".join(SPECIAL) + r")[ \t]*\n(.*?)^```[ \t]*$", re.M | re.S)


# Sections shown as a row of steps on one page. `chapter:` is the position in the row.
STEP_SECTIONS = {"acquire-codebase"}


class LessonError(ValueError):
    pass


@dataclass
class Quiz:
    id: str
    question: str
    options: list[str]
    correct: set[int]
    explanation: str

    @property
    def multi(self) -> bool:
        return len(self.correct) > 1


@dataclass
class Exercise:
    id: str
    title: str
    prompt: str
    hints: list[str]
    solution: str
    ordered: bool


@dataclass
class Sandbox:
    id: str
    title: str
    starter: str


@dataclass
class PyExercise:
    id: str
    title: str
    kind: str                       # "refactor" (make smelly code clean) or "spec" (write it from a prompt)
    prompt: str
    hints: list[str]
    checks: list[tuple[str, str]]   # smell rules, see pybox.RULES
    starter: str
    tests: str
    solution: str
    timeout_message: str = ""       # shown when the tests run out of time (a performance test)
    packages: list[str] = field(default_factory=list)   # third-party import names, e.g. ["fastapi", "httpx2"]

    @property
    def timeout(self) -> float:
        return pybox.PACKAGE_TIMEOUT_S if self.packages else pybox.TIMEOUT_S


@dataclass
class Challenge:
    """Work done outside the app (terminal, Git, a repo): the learner ticks each step."""
    id: str
    title: str
    intro: str
    steps: list[str]
    note: str                       # shown once every step is ticked


@dataclass
class Diagram:
    """A picture drawn from Graphviz DOT text. Not graded."""
    title: str
    dot: str


Block = str | Quiz | Exercise | Sandbox | PyExercise | Challenge | Diagram   # str = plain Markdown


@dataclass
class Lesson:
    slug: str
    path: Path
    title: str
    phase: int | None
    week: int | None
    minutes: int | None
    summary: str
    section: str = "main"
    chapter: int | None = None
    draft: bool = False
    step_name: str = ""             # short name in the step picker, e.g. "Map" (empty: not a numbered step)
    setup: str = ""
    blocks: list[Block] = field(default_factory=list)

    @property
    def graded(self) -> list[Quiz | Exercise | PyExercise | Challenge]:
        return [b for b in self.blocks if isinstance(b, (Quiz, Exercise, PyExercise, Challenge))]

    @property
    def where(self) -> str:
        parts = []
        if self.chapter is not None:
            if self.section not in STEP_SECTIONS:
                parts.append(f"Chapter {self.chapter}")
            elif self.step_name:
                parts.append(f"Step {self.chapter}")
        if self.phase is not None:
            parts.append(f"Phase {self.phase}" + (f" · week {self.week}" if self.week else ""))
        if self.minutes:
            parts.append(f"~{self.minutes} min")
        return " · ".join(parts)


def slugify(text: str) -> str:
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "item"


def _unique(base: str, seen: dict[str, int]) -> str:
    seen[base] = seen.get(base, 0) + 1
    return base if seen[base] == 1 else f"{base}-{seen[base]}"


def parse_front_matter(text: str, name: str) -> tuple[dict[str, str], str]:
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise LessonError(f"{name}: missing front matter (--- title: ... ---) at the top")
    meta = {}
    for line in match.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep:
            key = key.strip()
            # "phase: 2   # comment" is allowed for the number fields
            meta[key] = value.split("#")[0].strip() if key in ("phase", "week", "minutes", "chapter") else value.strip()
    if not meta.get("title"):
        raise LessonError(f"{name}: front matter needs a title")
    return meta, text[match.end():]


def parse_quiz(body: str, seen: dict[str, int], where: str) -> Quiz:
    question, options, correct, explanation = [], [], set(), []
    for line in body.splitlines():
        option = re.match(r"^- \[( |x|X)\] (.+)$", line)
        if option:
            if option.group(1) != " ":
                correct.add(len(options))
            options.append(option.group(2).strip())
        elif line.startswith(">"):
            explanation.append(line[1:].strip())
        elif not options:
            question.append(line)
    question_md = "\n".join(question).strip()
    if not question_md or len(options) < 2 or not correct:
        raise LessonError(f"{where}: a quiz needs a question, 2+ options and at least one `- [x]`")
    return Quiz(_unique("q-" + slugify(question_md), seen), question_md, options, correct, "\n".join(explanation))


def parse_challenge(body: str, seen: dict[str, int], where: str) -> Challenge:
    title, intro, steps, note = "", [], [], []
    for line in body.splitlines():
        step = re.match(r"^- \[[ xX]\] (.+)$", line)
        if step:
            steps.append(step.group(1).strip())
        elif line.startswith(">"):
            note.append(line[1:].strip())
        elif line.startswith("title:") and not title and not intro:
            title = line.partition(":")[2].strip()
        elif not steps:
            intro.append(line)
    if not title or not steps:
        raise LessonError(f"{where}: a challenge needs a `title:` line and at least one `- [ ]` step")
    return Challenge(_unique("c-" + slugify(title), seen), title, "\n".join(intro).strip(), steps, "\n".join(note))


def parse_exercise(body: str, seen: dict[str, int], where: str) -> Exercise:
    head, sep, solution = body.partition("\n---\n")
    if not sep or not solution.strip():
        raise LessonError(f"{where}: an sql-exercise needs a `---` line followed by the solution query")
    title, hints, ordered, prompt = "", [], False, []
    for line in head.splitlines():
        key = re.match(r"^(title|hint|order):\s*(.*)$", line)
        if not key:
            prompt.append(line)
        elif key.group(1) == "title":
            title = key.group(2).strip()
        elif key.group(1) == "hint":
            hints.append(key.group(2).strip())
        else:
            ordered = key.group(2).strip().lower() in ("true", "yes", "1")
    prompt_md = "\n".join(prompt).strip()
    title = title or prompt_md.split("\n")[0][:60]
    return Exercise(_unique("s-" + slugify(title), seen), title, prompt_md, hints, solution.strip(), ordered)


def parse_sandbox(body: str, seen: dict[str, int]) -> Sandbox:
    lines = body.splitlines()
    title = "Sandbox"
    if lines and lines[0].startswith("title:"):
        title = lines.pop(0).partition(":")[2].strip()
    return Sandbox(_unique("x-" + slugify(title), seen), title, "\n".join(lines).strip())


def parse_diagram(body: str, where: str) -> Diagram:
    first, _, dot = body.partition("\n")
    if not first.startswith("title:") or not dot.strip():
        raise LessonError(f"{where}: a diagram needs a `title:` line followed by Graphviz text")
    return Diagram(first.partition(":")[2].strip(), dot.strip())


PY_PART = re.compile(r"^--- (starter|tests|solution)[ \t]*$", re.M)


def parse_py_exercise(body: str, seen: dict[str, int], where: str) -> PyExercise:
    pieces = PY_PART.split(body)
    head, parts = pieces[0], dict(zip(pieces[1::2], pieces[2::2]))
    missing = [name for name in ("starter", "tests", "solution") if name not in parts]
    if missing:
        raise LessonError(f"{where}: a py-exercise needs `--- starter`, `--- tests` and `--- solution` parts "
                          f"(missing: {', '.join(missing)})")
    title, kind, hints, checks, prompt, timeout_message, packages = "", "spec", [], [], [], "", []
    for line in head.splitlines():
        key = re.match(r"^(title|kind|hint|check|timeout_message|packages):\s*(.*)$", line)
        if not key:
            prompt.append(line)
            continue
        name, value = key.group(1), key.group(2).strip()
        if name == "title":
            title = value
        elif name == "kind":
            if value not in ("refactor", "spec"):
                raise LessonError(f"{where}: kind must be `refactor` or `spec`, not `{value}`")
            kind = value
        elif name == "hint":
            hints.append(value)
        elif name == "timeout_message":
            timeout_message = value
        elif name == "packages":
            packages = value.split()
        else:
            try:
                checks.append(pybox.parse_rule(value))
            except ValueError as err:
                raise LessonError(f"{where}: {err}") from None
    prompt_md = "\n".join(prompt).strip()
    title = title or prompt_md.split("\n")[0][:60]
    code = {name: text.strip("\n") + "\n" for name, text in parts.items()}
    return PyExercise(_unique("p-" + slugify(title), seen), title, kind, prompt_md, hints, checks,
                      code["starter"], code["tests"], code["solution"], timeout_message, packages)


def load_lesson(path: Path) -> Lesson:
    meta, body = parse_front_matter(path.read_text(encoding="utf-8"), path.name)

    def as_int(key: str) -> int | None:
        value = meta.get(key, "")
        return int(value) if value.isdigit() else None

    lesson = Lesson(path.stem, path, meta["title"], as_int("phase"), as_int("week"), as_int("minutes"),
                    meta.get("summary", ""), section=meta.get("section", "main") or "main",
                    chapter=as_int("chapter"), draft=meta.get("draft", "").lower() in ("true", "yes", "1"),
                    step_name=meta.get("step_name", ""))
    seen: dict[str, int] = {}
    position = 0
    for n, match in enumerate(FENCE.finditer(body), start=1):
        before = body[position:match.start()].strip()
        if before:
            lesson.blocks.append(before)
        kind, content = match.group(1), match.group(2)
        where = f"{path.name}, block {n} ({kind})"
        if kind == "quiz":
            lesson.blocks.append(parse_quiz(content, seen, where))
        elif kind == "sql-exercise":
            lesson.blocks.append(parse_exercise(content, seen, where))
        elif kind == "sql-sandbox":
            lesson.blocks.append(parse_sandbox(content, seen))
        elif kind == "py-exercise":
            lesson.blocks.append(parse_py_exercise(content, seen, where))
        elif kind == "challenge":
            lesson.blocks.append(parse_challenge(content, seen, where))
        elif kind == "diagram":
            lesson.blocks.append(parse_diagram(content, where))
        else:
            lesson.setup += content
        position = match.end()
    rest = body[position:].strip()
    if rest:
        lesson.blocks.append(rest)
    return lesson


def check_py_exercise(ex: PyExercise) -> list[str]:
    """A solution must pass its tests and checks. A refactor starter must pass the
    tests too (same behaviour) but break at least one check (something to fix).
    Skipped when a package the exercise needs is missing: the page says how to add it."""
    if pybox.missing_packages(ex.packages):
        return []
    problems = []
    if ex.packages:
        pybox.warm_up(tuple(ex.packages))
    report = pybox.run_tests(ex.solution, ex.tests, ex.timeout)
    if not report.ok:
        problems.append(f"Solution of “{ex.title}” fails its tests: {report.error or report.failed or 'no tests ran'}")
    smells = pybox.check_smells(ex.solution, ex.checks)
    if smells:
        problems.append(f"Solution of “{ex.title}” breaks its own checks: {'; '.join(smells)}")
    if ex.kind == "refactor":
        report = pybox.run_tests(ex.starter, ex.tests, ex.timeout)
        if not report.ok:
            problems.append(f"Starter of refactor “{ex.title}” should pass the tests: "
                            f"{report.error or report.failed or 'no tests ran'}")
        if not pybox.check_smells(ex.starter, ex.checks):
            problems.append(f"Starter of refactor “{ex.title}” passes every check, so there is nothing to fix.")
    return problems


def check_lesson(lesson: Lesson) -> list[str]:
    """Problems an author should fix: broken setup SQL, a failing solution, a refactor with nothing to fix."""
    if not lesson.setup and any(isinstance(b, (Exercise, Sandbox)) for b in lesson.blocks):
        return ["The lesson has SQL exercises but no sql-setup block."]
    problems = []
    for block in lesson.blocks:
        if isinstance(block, Exercise):
            result = sqlbox.run(lesson.setup, block.solution)
            if result.error:
                problems.append(f"Solution of “{block.title}” fails: {result.error}")
        elif isinstance(block, PyExercise):
            problems += check_py_exercise(block)
    return problems


def load_lessons(lessons_dir: Path = LESSONS_DIR, section: str | None = None) -> tuple[list[Lesson], list[str]]:
    """Return (lessons sorted by phase/week or chapter, error messages for files that failed).

    With `section`, only lessons whose front matter `section:` matches (default "main").
    Errors are always returned for every file: a broken file has no known section.
    """
    lessons, errors = [], []
    for path in sorted([*lessons_dir.glob("*.md"), *lessons_dir.glob("*/*.md")]):
        if path.name.lower() == "readme.md" or path.name.startswith("_"):
            continue
        try:
            lessons.append(load_lesson(path))
        except LessonError as err:
            errors.append(str(err))
    if section is not None:
        lessons = [lesson for lesson in lessons if lesson.section == section]
    lessons.sort(key=lambda l: (l.phase if l.phase is not None else 99, l.chapter or 0, l.week or 0, l.slug))
    return lessons, errors
