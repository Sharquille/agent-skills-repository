# Study kit

An agent skill that turns a textbook chapter, lecture slides, or notebook
screenshots into a study kit:

- a concept map and quiz-sort maps,
- Core notes built only from your own sources,
- a `Practice.md` self-test bank,
- one printable notebook PDF per section, plus a whole-course map.

It works with any agent that reads `SKILL.md` skills, including OpenCode,
Claude Code, and Codex CLI.

## Requirements

- A Mac. Text recognition uses Apple's Vision framework, and the notebook PDF
  is printed through Google Chrome.
- [Google Chrome](https://www.google.com/chrome/) in `/Applications`.
- Python 3.10 or later with the `markdown` package:

  ```bash
  brew install python
  ```

  ```bash
  python3 -m pip install markdown
  ```

- Xcode Command Line Tools, which provide `swift`:

  ```bash
  xcode-select --install
  ```

## Install

Copy this `study-kit` folder into your agent's skills folder. The folder name
must stay `study-kit`.

| Agent | Skills folder |
| --- | --- |
| OpenCode | `~/.config/opencode/skills/` |
| Claude Code | `~/.claude/skills/` |
| Codex CLI and other agents | `~/.agents/skills/` |

For example, for OpenCode:

```bash
mkdir -p ~/.config/opencode/skills && cp -R study-kit ~/.config/opencode/skills/
```

Restart the agent after copying.

## First use

Open your agent and ask, for example: *"Use the study-kit skill to build
section 1.1 from ~/Downloads/chapter1.pdf."*

On the first run the agent asks you:

1. Which folder should hold your study work.
2. Optional labels for filing notebooks: your school name and the term.
3. Whether this is for graded classes (your own sources only) or for
   self-study and certifications (web research allowed).
4. The course code and title (for example `BIO-101`, `Biology`), and which
   week of your course the section belongs to.

Before it creates anything, it shows you the list of folders it plans to make
and waits for your yes. It never moves, deletes, or overwrites your files.
Your answers are saved in `~/.config/study-kit/config.json`, so it asks only
once. To change the study folder later, ask the agent to "move my study
folder"; it updates the setting, and you move your existing course folders
yourself.

## What you get

```text
<your study folder>/
  BIO-101/
    Chapter-Kits/            maps, notes, ledger, Practice.md per section
    Week-01_Notebooks/Work/  BIO-101_1.1_Cells_GoodNotes.pdf
    00-Course-Guide/         BIO-101_Course-Overview_GoodNotes.pdf
```

The PDFs open in GoodNotes, Notability, or any PDF reader. `Practice.md` reads
best in Obsidian, where the answers fold away until you tap them.

Figures in the notes are drawn as bold scenes in one fixed palette: a wall that
blocks, a tunnel that protects, an attacker on the path. They can also use numbered
keys, nested zones, owner brackets, side-by-side panels, router, switch,
firewall, and access-point symbols, and 199 bundled outline icons (servers,
locks, users, charts, kanban boards, and more). The icons ship inside the
skill, so nothing is downloaded when a notebook is built.

## Good to know

- **Free models work**, but they write rougher notes. Read the Core notes
  before you study from them.
- **Second review:** after drafting, the skill asks for an independent check
  of the notes. If you have a second model or CLI, it uses that. If not, it
  runs a fresh-context check with the same model, or it leaves the section
  marked as not yet reviewed.
- **No homework writing:** the skill teaches from your sources. It will not
  write graded essays, posts, or homework.
- **Running the tests** (optional):

  ```bash
  python3 -m unittest discover -s ~/.config/opencode/skills/study-kit/tests
  ```

## License

MIT. The bundled icons are MIT too: Tabler Icons
(`scripts/icons/LICENSE-tabler.txt`) and Microsoft Fluent UI System Icons
(`scripts/icons/LICENSE-fluent.txt`).
