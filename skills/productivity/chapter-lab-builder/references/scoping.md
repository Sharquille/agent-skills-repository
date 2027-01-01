# Agree what to build

A lab that answers the wrong question is lost work, however well it runs. So settle these
points before the first case. Most of them you can find out yourself.

## Look first

- What did the learner say already, now or in an earlier session? Don't ask it again.
- Is there a kit with this chapter, or a folder with labs of the same course?
- Where can it run? `scripts/find_setup.sh` tells you.

## Nothing to ask

For a chapter with a ready kit, or a repair of a lab that exists, these are the answers.
Say them in two sentences, and start.

| Point | Answer |
| --- | --- |
| For whom | The learner, who has read the chapter |
| What they train | The commands and tools of the chapter |
| Size | Three to five cases |
| Where | The first row that fits in `setups.md` |
| Help | The text says what to do; the full command comes after a click |
| Who sees it | Only the learner, until they say otherwise |

## Questions

For a subject without a chapter, ask what is still open, in plain words. Use the question
tool if you have one. Ask everything in one go: at most four questions, each with two to
four answers, and the one you advise first. Leave out a question if every answer would
lead to the same lab.

| Ask | Answers to offer | What it changes |
| --- | --- | --- |
| **What do you want to be able to do afterwards?** | Three or four things, made from the subject: "say why a card was declined", not "payments". More than one may be chosen | The cases. Each one trains a decision from this list |
| **Who is it for?** | Me, while I learn it. People who know nothing about it. People who work with it | The first lesson, and how many words need an explanation |
| **What must get stronger?** | Understanding: what happens, what goes wrong, what solves it. The tools: commands and programs. Both | The form: see "Two forms" in `subject-labs.md` |
| **How big is the first version?** | A trial: one lesson and one case. Three to five cases. A series with lessons | How much you build before the learner has seen it. Advise the trial for anything new |

These come up only sometimes:

| Ask | When |
| --- | --- |
| **Where should it run?** | `find_setup.sh` found more than one good place |
| **Will other people see it?** | It isn't clear. If yes, read "When others will see it" in `subject-labs.md` |
| **Is there a situation that it must stay away from?** | Others will see it, and the subject is close to the learner's work. They needn't explain. Never write the answer in a file, a commit or a page |

Never ask what you can look up, and never ask about the inside: file names, images, the
language of a script. Choose those, and say it only if it matters to the learner.

## Write it down in six lines

Show this in the conversation. For a subject, wait for a yes before you build.

```text
For:           who it is for, and what they know already
Afterwards:    what they can do that they couldn't before
Cases:         one line each: who calls, and what they say
Runs on:       the place, its memory, and what the learner must have
Not in it:     what you leave out, and why
Finished when: what must work before it counts as done
```

The learner will solve these cases. So give the complaint, and never the cause: not
here, not in a progress report, and not when you hand it over.

If the plan changes while you build, change these lines and say so. New wishes that
don't fit them go on a list for afterwards, unless the learner wants them now.
