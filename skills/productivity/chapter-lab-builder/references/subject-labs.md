# A lab about a subject

For a lab that doesn't come from a study chapter: card payments, DNS, backups. First
agree what to build, with `scoping.md`.

## Where the cases come from

Without checked notes, every case needs a public page that shows that this really
happens: an outage report, a maker's documentation, a standard, a support forum where
people describe the problem. Put its address in `case.md`, in place of `sections:`,
`objectives:` and `new exam:`:

```text
source: https://example.com/report
```

- Read the page; a search result isn't a source. If a site refuses, use another.
- Look up the facts that the case depends on at the one who decides them: the maker, the
  standard, the card network.
- Link the page under `## Afterwards`, where it gives nothing away any more.
- A subject lab has no `reading.md`, no **On the exam** and no column for the course section.
- It goes in `~/development/<subject>-labs/<lab>/`, with a page of its own like a course. Take
  a second number for `10.N.x.0/24` that no other lab has, from 200 up. `check_lab.py`, without
  `--kit`, says so if another lab uses that network.

When the first version works, compare it with what people ask for help with in public.
Give the learner a short list of what is missing, most useful first, and let them choose.

## Two forms

| What must get stronger | Form |
| --- | --- |
| The tools | The template: tasks on the page, commands in the Terminal |
| Understanding | A page of its own that also holds the tools, next to real machines. There is no template for it. Start from an earlier lab of the learner that has one, if there is one |
| Understanding, and nothing has to run for it | No lab. Use practice-playground |

Somebody who must understand a payment shouldn't first have to learn Wireshark. So with a
page of its own, the learner reads messages, logs and settings there, in a readable form,
and repairs things there too. The command for the same thing comes at the end, under "Go
further", so nothing is lost for those who want it. Keep the command line only where it is
the subject, such as a route on a router.

## A page of its own

Build one lesson and one case first, and let the learner use them. Move on to the rest
only after that: a mistake in the form costs least there. Then hold on to these rules:

- **A scene opens each case**: who you are today, who calls, and what they say. Then one
  task on the screen at a time. If it takes minutes of reading to know what to do, it is
  a book and not a lab.
- **The tool is next to the task**, on the same page. Nobody should have to close a tab
  to get back.
- **Show only what this task needs.** A task that only asks a question shows no tool. Other
  tools can be one click away. Let a test compare the tools of each case with its text.
- **Each tool looks different**, with its own name, colour and sign. A message looks like the
  real screen for it, with numbered fields, and not like a chat.
- **Use the width.** No tables that are cut off, and no empty half of the screen.
- **Use the words of the trade**, the same everywhere, and explain each one where it first
  appears. Look them up: a wrong word teaches something that must be unlearned.
- **A right answer stays right.** Once a task is solved, its fields can't be changed.
- **Before the first lesson starts**, try every button and every machine. What isn't ready
  says so and says what to do; it doesn't fail without a word.
- **It cleans up after itself.** Everything it writes has a limit, in memory and on disk. It
  stops when nobody has used it for some hours, and quitting leaves nothing running. A
  script that deletes shows its list first, and waits for a yes.

After you make something simpler, list what a learner could do before and what they can do
now. If something went missing, put it back.

## When others will see it

- Everything is made up: people, companies, numbers. A case that looks like a real
  situation at the learner's work goes out, and nothing public says why.
- Show the first screen to somebody who doesn't know the subject. Can they say after a
  minute what this is and what to click? If not, repair that before you add anything.
- Use one story and the same words in the lab, its README and its website.
- The README is short, with one way to start. Details go to pages of their own. Name only what
  everybody needs; an extra gets one sentence.
- Search the whole history for secrets and private data, also in pictures and videos,
  before a repository becomes public. Add a licence, and say how to report a problem.
- If people download a file, make it from what is in Git (`git archive`), and show its SHA-256
  next to the link. Then test **that** file, downloaded, in an empty folder.
- Let a test compare the version in the instructions with the version of the lab. Old file
  names in the steps are easy to miss.
- Publishing, and every change after it, needs the learner's yes. Say what you didn't
  test, such as the steps on Windows.
