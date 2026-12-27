"""The Learn, Clean Code, FastAPI Microservices and Acquire a Codebase pages: interactive lessons
from ../lessons/.

The pages share the same code; a lesson's front matter `section:` decides which page shows it
("main" -> Learn, "clean-code" -> Clean Code, "fastapi-microservices" -> FastAPI Microservices,
"acquire-codebase" -> Acquire a Codebase).
"""

from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import streamlit as st

import lessons as lessons_mod
import pybox
import sqlbox
import store
import tutor
from lessons import Challenge, Diagram, Exercise, Lesson, PyExercise, Quiz, Sandbox
from views import Ctx, flash, get_ctx

# Monospace font in the code editors (each editor sits in a container keyed "codeed-...").
EDITOR_CSS = """<style>
[class*="st-key-codeed-"] textarea {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 0.88rem; line-height: 1.5;
}
</style>"""

# Tab / Shift+Tab indent and dedent by 4 spaces inside the code editors (not in other text areas).
# Esc first, then Tab, moves focus out as usual. execCommand keeps undo working and fires the
# input event Streamlit listens to.
EDITOR_JS = """<script>
if (!window.__codeTabInstalled) {
  window.__codeTabInstalled = true;
  let escaped = false;
  document.addEventListener("keydown", (e) => {
    const ta = e.target;
    if (!(ta instanceof HTMLTextAreaElement) || !ta.closest('[class*="st-key-codeed-"]')) return;
    if (e.key === "Escape") { escaped = true; return; }
    if (e.key !== "Tab" || e.ctrlKey || e.metaKey || e.altKey) { escaped = false; return; }
    if (escaped) { escaped = false; return; }
    e.preventDefault();
    const text = ta.value, start = ta.selectionStart, end = ta.selectionEnd;
    const lineStart = text.lastIndexOf("\\n", start - 1) + 1;
    if (!e.shiftKey && start === end) {
      document.execCommand("insertText", false, "    ");
      return;
    }
    const blockEnd = end > start && text[end - 1] === "\\n" ? end - 1 : end;
    const lines = text.slice(lineStart, blockEnd).split("\\n");
    const changed = lines.map((l) => e.shiftKey ? l.replace(/^ {1,4}/, "") : "    " + l).join("\\n");
    ta.setSelectionRange(lineStart, blockEnd);
    document.execCommand("insertText", false, changed);
    ta.setSelectionRange(lineStart, lineStart + changed.length);
  });
}
</script>"""
DEFAULT_QUERY = "-- Write your query here\n"


def _md(text: str) -> str:
    """Relative links point at files in the repo and can't open in the app: show them as bold text."""
    return re.sub(r"\[([^\]]+)\]\((?!https?://|#)[^)]*\)", r"**\1**", text)


def _table(result: sqlbox.Result) -> None:
    columns, seen = [], {}
    for name in result.columns:  # SELECT * over a JOIN can repeat names like "id"
        seen[name] = seen.get(name, 0) + 1
        columns.append(name if seen[name] == 1 else f"{name} ({seen[name]})")
    st.dataframe(pd.DataFrame(result.rows, columns=columns), hide_index=True, width="stretch")
    st.caption(f"{len(result.rows)} row{'s' * (len(result.rows) != 1)}"
               + (f" (showing the first {sqlbox.MAX_ROWS})" if result.truncated else ""))


def _lesson_entry(ctx: Ctx, slug: str) -> dict:
    return ctx.state["lessons"].get(slug, {})


def _after_record(lesson: Lesson, state: dict) -> None:
    """Celebrate (once) when every quiz and exercise in the lesson is done."""
    graded = {b.id for b in lesson.graded}
    entry = state["lessons"].get(lesson.slug, {})
    if graded and graded <= store.lesson_done_ids(state, lesson.slug) and not entry.get("completed"):
        store.update(lambda s: store.mark_lesson_completed(s, lesson.slug))
        flash("Lesson complete — well done!", "🎓", balloons=True)


def _open_key(section: str) -> str:
    """Session key holding the open lesson. "lesson" for the main page (This week uses it too)."""
    return "lesson" if section == "main" else f"lesson:{section}"


def _open(section: str, slug: str) -> None:
    st.session_state[_open_key(section)] = slug


def _close(section: str) -> None:
    st.session_state.pop(_open_key(section), None)
    st.query_params.clear()


@st.cache_data(show_spinner="Checking the lesson's exercises…", max_entries=50)
def _author_problems(path: str, text: str) -> list[str]:
    """check_lesson runs every Python solution in a subprocess: cache it until the file changes."""
    del text   # only part of the cache key
    return lessons_mod.check_lesson(lessons_mod.load_lesson(Path(path)))


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

SECTIONS = {
    "main": ("Learn", "Interactive lessons: read, answer quick checks, and write real queries that are checked "
                      "automatically.", lessons_mod.LESSONS_DIR / "README.md"),
    "clean-code": ("Clean Code in Python",
                   "The ideas of *Clean Code* (Robert C. Martin), one chapter at a time, with Python examples. "
                   "Spot the smell, refactor messy code until the tests pass and the smells are gone, "
                   "and write clean functions from a spec.",
                   lessons_mod.LESSONS_DIR / "clean-code" / "README.md"),
    "fastapi-microservices": ("FastAPI Microservices",
                              "The ideas of *Building Python Microservices with FastAPI* (Sherwin John C. Tragura), "
                              "one chapter at a time, with today's FastAPI. Write real endpoints for a small bank "
                              "API; the tests call them the way a client would.",
                              lessons_mod.LESSONS_DIR / "fastapi-microservices" / "README.md"),
    "acquire-codebase": ("Acquire a Codebase",
                         "How to take over a program someone else wrote, in seven steps. Each step is shown on a "
                         "real project, with the commands, the output, the notes and the drawings.",
                         lessons_mod.LESSONS_DIR / "acquire-codebase" / "README.md"),
}


# Sections that follow a book: how many chapters it has (some files cover several chapters).
CHAPTER_TOTALS = {"clean-code": 17, "fastapi-microservices": 11}


def _chapter_progress(all_lessons: list[Lesson], total: int) -> None:
    interactive = len({l.chapter for l in all_lessons if l.chapter is not None and not l.draft})
    st.progress(interactive / total, text=f"{interactive} / {total} chapters interactive "
                                          f"(the rest are reading-only outlines for now)")


def learn_page() -> None:
    lessons_page("main")


def clean_code_page() -> None:
    lessons_page("clean-code")


def fastapi_page() -> None:
    lessons_page("fastapi-microservices")


def acquire_codebase_page() -> None:
    steps_page("acquire-codebase")


def steps_page(section: str) -> None:
    """A section shown as one page: a row of steps on top, the chosen step below."""
    ctx = get_ctx()
    all_lessons, errors = lessons_mod.load_lessons(section=section)
    title, caption, _ = SECTIONS[section]
    st.title(title, anchor=False)
    st.caption(caption)
    for error in errors:
        st.error(error, icon=":material/error:")
    if not all_lessons:
        st.info("No steps found for this section.", icon=":material/school:")
        return
    by_slug = {lesson.slug: lesson for lesson in all_lessons}
    key, picker = _open_key(section), f"step:{section}"
    slug = st.session_state.get(key) or st.query_params.get("lesson")
    slug = slug if slug in by_slug else all_lessons[0].slug

    def label(option: str) -> str:
        lesson = by_slug[option]
        name = f"{lesson.chapter} {lesson.step_name}" if lesson.step_name else lesson.title
        completed = _lesson_entry(ctx, option).get("completed")
        return f":material/check: {name}" if completed else name

    st.session_state[picker] = slug
    st.segmented_control("Step", list(by_slug), key=picker, format_func=label, label_visibility="collapsed",
                         on_change=_pick_step, args=(section, picker))
    st.session_state[key] = slug
    st.query_params["lesson"] = slug   # so a browser refresh keeps the step open
    lesson_view(ctx, by_slug[slug])

    position = list(by_slug).index(slug)
    if position + 1 < len(all_lessons):
        following = all_lessons[position + 1]
        st.button(f"Next: {following.title}", key=f"next-{slug}", icon=":material/arrow_forward:", type="primary",
                  on_click=_open, args=(section, following.slug))


def _pick_step(section: str, picker: str) -> None:
    if st.session_state[picker]:   # clicking the selected step again clears the picker: keep the step open
        _open(section, st.session_state[picker])


def lessons_page(section: str) -> None:
    ctx = get_ctx()
    all_lessons, errors = lessons_mod.load_lessons(section=section)
    for error in errors:
        st.error(error, icon=":material/error:")
    by_slug = {lesson.slug: lesson for lesson in all_lessons}
    key = _open_key(section)
    slug = st.session_state.get(key) or st.query_params.get("lesson")
    if slug in by_slug:
        st.session_state[key] = slug
        st.query_params["lesson"] = slug   # so a browser refresh keeps the lesson open
        lesson_view(ctx, by_slug[slug])
    else:
        lesson_list(ctx, section, all_lessons)


def lesson_list(ctx: Ctx, section: str, all_lessons: list[Lesson]) -> None:
    title, caption, readme = SECTIONS[section]
    st.title(title, anchor=False)
    st.caption(caption)
    if section in CHAPTER_TOTALS:
        _chapter_progress(all_lessons, CHAPTER_TOTALS[section])
    if not all_lessons:
        st.info("No lessons yet. Add a Markdown file to `cs-foundation/lessons/` (see the README there).",
                icon=":material/school:")
    current_phase, current_week = ctx.plan.locate(ctx.week)
    columns = st.columns(2, gap="medium")
    for i, lesson in enumerate(all_lessons):
        graded = [b.id for b in lesson.graded]
        done = len(store.lesson_done_ids(ctx.state, lesson.slug) & set(graded))
        completed = _lesson_entry(ctx, lesson.slug).get("completed")
        with columns[i % 2], st.container(border=True):
            st.markdown(f"#### {lesson.title}")
            with st.container(horizontal=True):
                if lesson.where:
                    st.badge(lesson.where, icon=":material/schedule:", color="gray")
                if lesson.phase == current_phase.number and lesson.week == current_week:
                    st.badge("This week", icon=":material/today:", color="blue")
                if completed:
                    st.badge(f"Completed {completed}", icon=":material/check:", color="green")
                if lesson.draft:
                    st.badge("Reading only", icon=":material/menu_book:", color="orange",
                             help="An outline: the key ideas, no exercises yet.")
            if lesson.summary:
                st.caption(lesson.summary)
            if graded:
                st.progress(done / len(graded), text=f"{done}/{len(graded)} checks done")
            label = "Read" if lesson.draft else (
                "Continue" if done and not completed else ("Review" if completed else "Start"))
            st.button(label, key=f"open-{lesson.slug}", on_click=_open, args=(section, lesson.slug),
                      type="secondary" if lesson.draft else "primary", icon=":material/arrow_forward:")

    if readme.exists():
        label = "How to write a lesson" if section == "main" else "About this section and the chapter roadmap"
        with st.expander(label, icon=":material/edit_note:"):
            st.markdown(_md(readme.read_text(encoding="utf-8")))


def lesson_view(ctx: Ctx, lesson: Lesson) -> None:
    st.html(EDITOR_CSS)
    st.html(EDITOR_JS, unsafe_allow_javascript=True)
    if lesson.section in lessons_mod.STEP_SECTIONS:
        st.header(lesson.title, anchor=False)   # the page already has a title and a step picker
    else:
        st.button("All lessons", icon=":material/arrow_back:", on_click=_close, args=(lesson.section,),
                  type="tertiary", key="lesson-back")
        st.title(lesson.title, anchor=False)
    tutor.set_context(lesson.title, _lesson_context(lesson))
    if lesson.where:
        st.caption(lesson.where)
    if lesson.draft:
        st.info("This chapter is an outline for now: read the key ideas. Quizzes and exercises come later.",
                icon=":material/edit_note:")
    for problem in _author_problems(str(lesson.path), lesson.path.read_text(encoding="utf-8")):
        st.error(problem, icon=":material/error:")

    graded = [b.id for b in lesson.graded]
    done = store.lesson_done_ids(ctx.state, lesson.slug) & set(graded)
    if graded:
        st.progress(len(done) / len(graded), text=f"{len(done)}/{len(graded)} quick checks, exercises and challenges done")

    if lesson.setup:
        with st.expander("Tables in this lesson", icon=":material/table_chart:"):
            previews = sqlbox.table_previews(lesson.setup)
            tabs = st.tabs([f"{name} ({len(r.rows)})" for name, r in previews.items()])
            for tab, result in zip(tabs, previews.values()):
                with tab:
                    _table(result)
            if st.toggle("Show the SQL that builds these tables", key=f"setup-sql:{lesson.slug}"):
                st.code(lesson.setup.strip(), language="sql")

    for block in lesson.blocks:
        if isinstance(block, str):
            st.markdown(_md(block))
        elif isinstance(block, Quiz):
            quiz_block(ctx, lesson, block)
        elif isinstance(block, Exercise):
            exercise_block(ctx, lesson, block)
        elif isinstance(block, Sandbox):
            sandbox_block(ctx, lesson, block)
        elif isinstance(block, PyExercise):
            py_exercise_block(ctx, lesson, block)
        elif isinstance(block, Challenge):
            challenge_block(ctx, lesson, block)
        elif isinstance(block, Diagram):
            diagram_block(block)

    if _lesson_entry(ctx, lesson.slug).get("completed"):
        st.success("You finished this lesson. Come back in a week and redo the exercises from a blank editor.",
                   icon=":material/school:")


# ---------------------------------------------------------------------------
# Blocks
# ---------------------------------------------------------------------------

def quiz_block(ctx: Ctx, lesson: Lesson, quiz: Quiz) -> None:
    key = f"quiz:{lesson.slug}:{quiz.id}"
    rec = _lesson_entry(ctx, lesson.slug).get("quiz", {}).get(quiz.id, {})
    with st.container(border=True):
        st.markdown(":material/quiz: **Quick check**"
                    + ("  :green-badge[:material/check: answered]" if rec.get("correct") else ""))
        st.markdown(_md(quiz.question))
        if quiz.multi:
            st.caption("Select all that apply.")
            chosen = {i for i, option in enumerate(quiz.options) if st.checkbox(option, key=f"{key}:opt{i}")}
        else:
            pick = st.radio("Answer", range(len(quiz.options)), index=None, key=f"{key}:pick",
                            format_func=lambda i: quiz.options[i], label_visibility="collapsed")
            chosen = set() if pick is None else {pick}

        if st.button("Check", key=f"{key}:check", disabled=not chosen, icon=":material/done:"):
            correct = chosen == quiz.correct
            state = store.update(lambda s: store.record_quiz(s, lesson.slug, quiz.id, correct))
            st.session_state[f"{key}:result"] = correct
            _after_record(lesson, state)
            st.rerun()

        result = st.session_state.get(f"{key}:result")
        attempts = rec.get("attempts", 0)
        if result is True:
            st.success("Correct!", icon=":material/check_circle:")
        elif result is False:
            st.error(f"Not quite. Have another look. (attempt {attempts})", icon=":material/cancel:")
        if quiz.explanation:
            if result is True or (result is None and rec.get("correct")):
                st.info(_md(quiz.explanation), icon=":material/lightbulb:")
            elif result is False and st.toggle("Show the explanation", key=f"{key}:explain"):
                st.info(_md(quiz.explanation), icon=":material/lightbulb:")


# Diagram colours: light boxes with dark text, and mid-grey lines that show on light and dark pages.
DIAGRAM_STYLE = """
  bgcolor="transparent"; fontname="Helvetica"; fontsize=12; fontcolor="#7a8394"; color="#8a93a3";
  node [shape=box, style="rounded,filled", fillcolor="#dbe9fb", color="#5b7fae", fontcolor="#1f2430",
        fontname="Helvetica", fontsize=12, margin="0.16,0.09"];
  edge [color="#8a93a3", fontcolor="#7a8394", fontname="Helvetica", fontsize=11];
"""


def diagram_block(diagram: Diagram) -> None:
    with st.container(border=True):
        st.markdown(f":material/draw: **{diagram.title}**")
        st.graphviz_chart(diagram.dot.replace("{", "{" + DIAGRAM_STYLE, 1), width="content")


def challenge_block(ctx: Ctx, lesson: Lesson, ch: Challenge) -> None:
    key = f"challenge:{lesson.slug}:{ch.id}"
    saved = _lesson_entry(ctx, lesson.slug).get("challenge", {}).get(ch.id, {}).get("steps", [])
    saved = (list(saved) + [False] * len(ch.steps))[:len(ch.steps)]   # steps may have been added/removed
    with st.container(border=True):
        st.markdown(f":material/flag: **Challenge: {ch.title}**"
                    + ("  :green-badge[:material/check: done]" if all(saved) else ""))
        if ch.intro:
            st.markdown(_md(ch.intro))
        ticks = [st.checkbox(_md(step), value=saved[i], key=f"{key}:step{i}") for i, step in enumerate(ch.steps)]
        if ticks != saved:
            state = store.update(lambda s: store.record_challenge(s, lesson.slug, ch.id, ticks))
            _after_record(lesson, state)
            st.rerun()
        if all(ticks) and ch.note:
            st.info(_md(ch.note), icon=":material/lightbulb:")


def _bump(key: str) -> None:
    st.session_state[key] = st.session_state.get(key, 0) + 1


def _toggle_solution(slug: str, exercise_id: str, key: str, kind: str = "sql") -> None:
    showing = not st.session_state.get(key, False)
    st.session_state[key] = showing
    if showing:
        store.update(lambda s: store.record_solution_viewed(s, slug, exercise_id, kind))


def _editor(key: str, initial: str, label: str = "SQL", height: int = 170, focus: str | None = None) -> str:
    """A code text area. `focus` is the exercise key the tutor should look at after an edit."""
    if key not in st.session_state:
        st.session_state[key] = initial
    with st.container(key="codeed-" + re.sub(r"[^a-zA-Z0-9-]", "-", key)):
        return st.text_area(label, key=key, height=height, label_visibility="collapsed",
                            on_change=tutor.focus if focus else None, args=(focus,) if focus else None)


def _lesson_context(lesson: Lesson) -> str:
    rel = lesson.path.resolve().relative_to(tutor.REPO_ROOT)
    return "\n".join([f"Lesson: {lesson.title}", *([lesson.where] if lesson.where else []),
                      f"Lesson file (markdown, readable): {rel}",
                      *(["This lesson is an outline (reading only)."] if lesson.draft else [])])


def _sql_context(ex: Exercise, query: str, out) -> str:
    parts = [f"SQL exercise: {ex.title}", f"Task:\n{ex.prompt.strip()}", f"My current query:\n```sql\n{query.strip()}\n```"]
    if out:
        got, ok, message = out
        parts.append(f"Last run: {'correct' if ok else 'wrong'}. {message}"
                     + (f"\nError: {got.error}" if got.error else ""))
    else:
        parts.append("Not run yet.")
    return "\n\n".join(parts)


def _py_context(ex: PyExercise, code: str, out) -> str:
    parts = [f"Python exercise ({ex.kind}): {ex.title}", f"Task:\n{ex.prompt.strip()}",
             f"Tests it must pass:\n```python\n{ex.tests.strip()}\n```"]
    if ex.checks:
        parts.append("Code-smell checks:\n" + "\n".join(f"- {pybox.describe_rule(r)}" for r in ex.checks))
    parts.append(f"My current code:\n```python\n{code.strip()}\n```")
    if out:
        report, smells = out
        if report.error:
            lines = [f"Error: {report.error}"]
        else:
            lines = [f"{len(report.passed)} passed, {len(report.failed)} failed."]
            lines += [f"FAILED {name}: {msg}" for name, msg in report.failed]
        lines += [f"Smell: {smell}" for smell in smells]
        if report.stdout:
            lines.append(f"Printed output:\n{report.stdout[-1500:]}")
        parts.append("Last test run:\n" + "\n".join(lines))
    else:
        parts.append("Tests not run yet.")
    return "\n\n".join(parts)


def exercise_block(ctx: Ctx, lesson: Lesson, ex: Exercise) -> None:
    key = f"sql:{lesson.slug}:{ex.id}"
    rec = _lesson_entry(ctx, lesson.slug).get("sql", {}).get(ex.id, {})
    expected = sqlbox.run(lesson.setup, ex.solution)
    with st.container(border=True):
        st.markdown(f"#### :material/terminal: {ex.title}"
                    + ("  :green-badge[:material/check: solved]" if rec.get("solved") else ""))
        st.markdown(_md(ex.prompt))
        st.caption(("Row order matters here. " if ex.ordered else "Row order doesn't matter here. ")
                   + "Column names don't matter; column order and values do.")
        with st.expander("Expected output", icon=":material/visibility:"):
            _table(expected)

        query = _editor(f"{key}:q", rec.get("last_query") or DEFAULT_QUERY, focus=key)
        hints_key, solution_key = f"{key}:hints", f"{key}:solution"
        hints_shown = st.session_state.get(hints_key, 0)
        attempted = rec.get("attempts", 0) > 0
        with st.container(horizontal=True):
            run = st.button("Run", icon=":material/play_arrow:", type="primary", key=f"{key}:run")
            if ex.hints:
                st.button(f"Hint {min(hints_shown + 1, len(ex.hints))}/{len(ex.hints)}", key=f"{key}:hint",
                          icon=":material/lightbulb:", disabled=hints_shown >= len(ex.hints),
                          on_click=_bump, args=(hints_key,))
            showing = st.session_state.get(solution_key, False)
            st.button("Hide solution" if showing else "Show solution", key=f"{key}:sol", icon=":material/key:",
                      disabled=not attempted, help=None if attempted else "Try at least once first.",
                      on_click=_toggle_solution, args=(lesson.slug, ex.id, solution_key), type="tertiary")

        for i, hint in enumerate(ex.hints[:hints_shown], start=1):
            st.info(f"**Hint {i}:** {_md(hint)}", icon=":material/lightbulb:")

        if run:
            got = sqlbox.run(lesson.setup, query)
            ok, message = sqlbox.compare(expected, got, ex.ordered)
            state = store.update(lambda s: store.record_sql(s, lesson.slug, ex.id, query, ok))
            st.session_state[f"{key}:out"] = (got, ok, message)
            tutor.focus(key)
            if ok:
                flash("Exercise solved!", "✅")
            _after_record(lesson, state)
            st.rerun()

        out = st.session_state.get(f"{key}:out")
        tutor.exercise_context(key, ex.title, _sql_context(ex, query, out))
        if out:
            got, ok, message = out
            if ok:
                st.success(message, icon=":material/check_circle:")
            else:
                st.error(message, icon=":material/cancel:")
            if got.columns:
                _table(got)

        if st.session_state.get(solution_key):
            st.code(ex.solution, language="sql")
            st.caption("Compare it with yours, then hide it and re-type the idea from memory.")


def sandbox_block(ctx: Ctx, lesson: Lesson, box: Sandbox) -> None:
    key = f"sbx:{lesson.slug}:{box.id}"
    saved = _lesson_entry(ctx, lesson.slug).get("sandbox", {}).get(box.id)

    def reset() -> None:
        st.session_state[f"{key}:q"] = box.starter
        st.session_state.pop(f"{key}:out", None)

    with st.container(border=True):
        st.markdown(f"#### :material/science: {box.title}")
        query = _editor(f"{key}:q", saved or box.starter)
        with st.container(horizontal=True):
            run = st.button("Run", icon=":material/play_arrow:", type="primary", key=f"{key}:run")
            st.button("Reset", icon=":material/restart_alt:", key=f"{key}:reset", on_click=reset, type="tertiary")
        if run:
            store.update(lambda s: store.save_sandbox(s, lesson.slug, box.id, query))
            st.session_state[f"{key}:out"] = sqlbox.run(lesson.setup, query)
        result = st.session_state.get(f"{key}:out")
        if result:
            if result.error:
                st.error(result.error, icon=":material/cancel:")
            elif result.columns:
                _table(result)
            else:
                st.caption("Statement ran. It returned no rows. (Changes are thrown away after each run.)")


PY_KINDS = {
    "refactor": (":material/auto_fix_high:", "Refactor",
                 "This code works (the tests already pass) but it smells. Clean it up: keep every test green "
                 "and make every check below pass."),
    "spec": (":material/code:", "Write to spec",
             "Write the code from the description. The tests below must pass, and so must the checks."),
}


def _start_command(packages: list[str]) -> str:
    extra = "".join(f" --with {name}" for name in packages)
    return f"uv run --with streamlit{extra} streamlit run cs-foundation/tracker/app.py"


def py_exercise_block(ctx: Ctx, lesson: Lesson, ex: PyExercise) -> None:
    key = f"py:{lesson.slug}:{ex.id}"
    rec = _lesson_entry(ctx, lesson.slug).get("py", {}).get(ex.id, {})
    icon, kind_label, kind_help = PY_KINDS[ex.kind]
    editor_key = f"{key}:code"

    def reset() -> None:
        st.session_state[editor_key] = ex.starter
        st.session_state.pop(f"{key}:out", None)

    with st.container(border=True):
        st.markdown(f"#### {icon} {ex.title}"
                    + ("  :green-badge[:material/check: solved]" if rec.get("solved") else ""))
        st.badge(kind_label, color="violet" if ex.kind == "refactor" else "blue")
        st.markdown(_md(ex.prompt))
        st.caption(kind_help)
        if ex.checks:
            st.markdown("**Checks**\n" + "\n".join(f"- {pybox.describe_rule(rule)}" for rule in ex.checks))
        with st.expander("Tests your code must pass", icon=":material/fact_check:"):
            st.code(ex.tests, language="python")

        st.caption("Tab indents by 4 spaces, Shift+Tab dedents. Press Esc, then Tab, to leave the editor.")
        missing = pybox.missing_packages(ex.packages)
        if missing:
            st.warning(f"This exercise needs {' and '.join(f'`{name}`' for name in missing)}. Stop the app and start "
                       f"it again with:\n```bash\n{_start_command(ex.packages)}\n```", icon=":material/package_2:")

        lines = max(ex.starter.count("\n"), ex.solution.count("\n")) + 3
        code = _editor(editor_key, rec.get("last_code") or ex.starter, label="Python",
                       height=min(max(lines * 22, 170), 520), focus=key)
        hints_key, solution_key = f"{key}:hints", f"{key}:solution"
        hints_shown = st.session_state.get(hints_key, 0)
        attempted = rec.get("attempts", 0) > 0
        with st.container(horizontal=True):
            run = st.button("Run tests", icon=":material/play_arrow:", type="primary", key=f"{key}:run",
                            disabled=bool(missing))
            if ex.hints:
                st.button(f"Hint {min(hints_shown + 1, len(ex.hints))}/{len(ex.hints)}", key=f"{key}:hint",
                          icon=":material/lightbulb:", disabled=hints_shown >= len(ex.hints),
                          on_click=_bump, args=(hints_key,))
            showing = st.session_state.get(solution_key, False)
            st.button("Hide solution" if showing else "Show solution", key=f"{key}:sol", icon=":material/key:",
                      disabled=not attempted, help=None if attempted else "Try at least once first.",
                      on_click=_toggle_solution, args=(lesson.slug, ex.id, solution_key, "py"), type="tertiary")
            st.button("Reset to starter", icon=":material/restart_alt:", key=f"{key}:reset",
                      on_click=reset, type="tertiary")

        for i, hint in enumerate(ex.hints[:hints_shown], start=1):
            st.info(f"**Hint {i}:** {_md(hint)}", icon=":material/lightbulb:")

        if run:
            with st.spinner("Running the tests…"):
                report = pybox.run_tests(code, ex.tests, ex.timeout, ex.timeout_message)
            smells = pybox.check_smells(code, ex.checks)
            solved = report.ok and not smells
            state = store.update(lambda s: store.record_py(s, lesson.slug, ex.id, code, solved))
            st.session_state[f"{key}:out"] = (report, smells)
            tutor.focus(key)
            if solved:
                flash("Exercise solved!", "✅")
            _after_record(lesson, state)
            st.rerun()

        out = st.session_state.get(f"{key}:out")
        tutor.exercise_context(key, ex.title, _py_context(ex, code, out))
        if out:
            _py_result(*out)

        if st.session_state.get(solution_key):
            st.code(ex.solution, language="python")
            st.caption("One clean answer, not the only one. Compare it with yours, then hide it and "
                       "redo the exercise from the starter, from memory.")


def _py_result(report: pybox.TestReport, smells: list[str]) -> None:
    if report.error:
        st.error(report.error, icon=":material/cancel:")
    elif report.ok and not smells:
        st.success(f"All {report.total} tests pass and the code is clean. Solved!", icon=":material/check_circle:")
    elif report.ok:
        st.warning(f"All {report.total} tests pass, but some checks fail. Keep refactoring.",
                   icon=":material/cleaning_services:")
    else:
        st.error(f"{len(report.failed)} of {report.total} tests fail.", icon=":material/cancel:")
    if not report.error:
        st.markdown("\n".join([f"- :green[:material/check:] `{name}`" for name in report.passed]
                              + [f"- :red[:material/close:] `{name}`: `{message.replace('`', '')}`" for name, message in report.failed]))
    for smell in smells:
        st.warning(smell, icon=":material/cleaning_services:")
    if report.stdout:
        with st.expander("Printed output", icon=":material/terminal:"):
            st.code(report.stdout, language="text")
