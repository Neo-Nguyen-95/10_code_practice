# Learning tracker

A small local website for following [the learning path](../learning-path.md) and tracking progress.

## Run it

From the repository root:

```bash
uv run --with-requirements cs-foundation/tracker/requirements.txt streamlit run cs-foundation/tracker/app.py
```

The packages are listed in [requirements.txt](requirements.txt). Only `streamlit` is needed for the app itself. The others are for the exercises on the **FastAPI Microservices** page.

It opens at <http://localhost:8501> and only accepts connections from this computer. Stop it with `Ctrl+C`.

Add `--server.runOnSave true` to reload the page on its own whenever a lesson or app file changes.

**Code editors:** Tab indents by 4 spaces and Shift+Tab dedents (also for several selected lines). To move focus out of an editor with the keyboard, press Esc, then Tab.

## Pages

| Page | What it does |
|---|---|
| **Dashboard** | This week's phase and status, progress bars (phase tasks, phase time used, whole path), metrics (tasks done, hours vs target, study streak, overdue), a study-hours chart with your target line, *Next up* tasks, and a **plan map** heatmap of every week |
| **This week** | Step through weeks with ◀ ▶ / *Now*; tick theory and project tasks; log study sessions; write the weekly journal |
| **Plan** | Timeline of all phases, **search across every task**, filter All/Open/Done, switch phases, and the *Done when* checklist |
| **Learn** | Interactive lessons from [../lessons/](../lessons/): explanations, quick-check quizzes, **SQL and Python exercises checked automatically** (Run, hints one at a time, solution after your first try), a free SQL sandbox, and **challenges** for work outside the app (terminal, Git, project tasks) that you tick off step by step. One lesson per week of the path, starting with Phase 0. A lesson linked to the current week gets an *Open lesson* button on **This week** |
| **Clean Code** (sidebar group *Deep Concepts*) | *Clean Code* by Robert C. Martin, chapter by chapter, with **Python** examples ([../lessons/clean-code/](../lessons/clean-code/README.md)). Spot-the-smell quizzes, **refactor** exercises (tests must stay green while automatic smell checks go from red to green), and **write-to-spec** exercises. Self-paced, not tied to a week |
| **FastAPI Microservices** (sidebar group *Deep Concepts*) | *Building Python Microservices with FastAPI*, chapter by chapter ([../lessons/fastapi-microservices/](../lessons/fastapi-microservices/README.md)), updated to today's FastAPI. Quick checks, exercises that **test a real FastAPI app** with `TestClient`, and challenges that build one bank API. Self-paced |
| **Acquire a Codebase** (sidebar group *Deep Concepts*) | How to take over a program someone else wrote, in seven steps ([../lessons/acquire-codebase/](../lessons/acquire-codebase/README.md)). A step picker at the top; each step is shown on a real project with commands, output, notes and diagrams, then a general version for any codebase. The last page is a cheat sheet with a blank `HANDOVER.md` |
| **Roadmap** (sidebar group *Data Job*) | Career roadmap for a senior data job in Vietnam, read from [../data-job/roadmap.md](../data-job/roadmap.md). Tab *Market demand*: skills senior postings ask for (Techcombank, FPT, bank AI roles), ranked and mapped to the phases, plus ITviec salaries. Tab *Roadmap*: Stage 0 → Senior DA/Analytics Engineer → Data Engineer → AI Engineer, each with skills, a banking-data project, free certificates and an *apply when* checkpoint. Tick items as you finish them (saved under `jobs` in `progress.json`). The Tutor sees the roadmap and your ticks |
| **Review** | Flashcards built from the recall questions in your journal. Answer first, check your notes, then mark *Got it* or *Again* |
| **Journal** | Every week's journal and study sessions; delete a session logged by mistake |
| **Tutor** (button at the bottom-right of every page) | An AI tutor chat, answered by your local `claude` CLI. See [AI tutor](#ai-tutor) |

**Log a study session** (sidebar button, or on *This week*): pick Theory/Project and a duration, add a note. Hours on every page come from these sessions.

Small rewards: a toast after each tick, and balloons when you finish a week.

**Sidebar → Settings:** *Pretend today is* (preview another week) and your *weekly target hours*.

**Light/dark mode:** follows your system. Switch it in the app menu (⋮ → Settings).

## Files

| File | Role |
|---|---|
| `app.py` | Entry point: navigation, sidebar |
| `views.py` | Dashboard, This week, Plan, Review, Journal, and shared widgets |
| `jobs.py` | The Data Job › Roadmap page: reads `../data-job/roadmap.md` (`# ` = tab, `## ` = stage, `- [ ] text {#id}` = checkbox) |
| `learn.py` | The Learn, Clean Code, FastAPI Microservices and Acquire a Codebase pages: lesson list, step picker, quizzes, SQL and Python exercises, sandbox, challenges, diagrams |
| `lessons.py` | Reads lessons from [../lessons/](../lessons/) (format: [lessons README](../lessons/README.md)) |
| `sqlbox.py` | Runs lesson SQL in a fresh in-memory SQLite database and checks results |
| `pybox.py` | Runs lesson Python and its tests in a separate process (3 s limit, or 10 s for exercises that need packages), and checks code smells with `ast` |
| `charts.py` | Altair charts (hours, plan map, timeline) |
| `plan.py` | Reads the plan from [../phases/](../phases/) (read-only) |
| `store.py` | Loads and saves `progress.json` |
| `tutor.py` | The AI tutor: runs `claude -p`, streams the answer, saves chats, and the floating chat panel |
| `tutor_chats.json` | Your tutor chats. Created on first use. Git-ignored (private) |
| `.streamlit/config.toml` | Theme colors (light and dark), local-only server |
| `progress.json` | **Your progress.** Created on first use. Commit it regularly so Git keeps the history |

## AI tutor

Click **Tutor** at the bottom-right of any page to open the chat.

- **It runs on your Claude subscription, not the API.** Each question runs `claude -p` with your logged-in Claude Code CLI, so there is no extra cost. It counts toward your normal Claude usage limits. `ANTHROPIC_API_KEY` is removed for the tutor, so the CLI never switches to API billing.
- **Pick the model for each question**: Opus, Sonnet or Haiku. These are the CLI aliases, so they always mean the latest models. One chat can mix models, and the tutor still remembers earlier questions. Each answer shows which model wrote it and how long it took.
- **It sees what you're working on.** With *Send context* on, it gets:
  - the page name
  - the open lesson (title and file path; it can read the lesson file)
  - the exercise you last **ran or edited**: its task, tests, smell checks, your current code and the last result

  Turn the toggle off to ask without context.
- **It can only read files.** It cannot edit anything or run commands. It gives hints first and the full solution only if you ask.
- **Chats are kept** in `tutor_chats.json`. The latest chat opens again after a refresh. Use the picker to go back to older chats, or **New** to start one. Tutor sessions run from `~/.learning-tutor`, so they don't show up in this repo's `claude --resume` list.

Needs: Claude Code installed and logged in (run `claude` once).

## How progress is saved

- **The plan** comes from the Markdown files in [../phases/](../phases/). Edit a phase file and refresh the page to see the change.
- **Ticks, study sessions, journal entries, flashcard progress and lesson results** are saved in `progress.json`. Every save writes a temporary file and swaps it in, so a crash cannot corrupt it.
- Each tick is linked to its task's **phase + track + title text**, not its row position:
  - Adding, removing or reordering rows, or moving a task to another week, is safe. Ticks stay on the right task.
  - **Rewording** a ticked task's title (the second column) breaks the link. The old tick is never moved silently. It appears on the Dashboard under *Ticks that no longer match a task*, where you can **Move** it to the reworded task or **Remove** it.
