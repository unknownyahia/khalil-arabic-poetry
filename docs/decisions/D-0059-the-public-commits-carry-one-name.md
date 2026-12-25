# D-0059: The public copy's commits carry Yahia's name alone, and the README says what Claude did

- Status: accepted
- Date: 25 December 2026
- Decided by: Yahia, at 09:33, when he made the public repository; Claude chose how
- Recorded: 25 December 2026, before the copy was pushed

## Context

In the working repository Yahia is the author of every commit and Claude its committer (D-0018). Of the 95 commits up to `c971641`,
72 also end with a line that names Claude as co-author, which GitHub shows beside the author, and 29 name it in their text: as the
agent, as the model that wrote the poems, or in a file's name (counted on 25 December). The public repository shows Yahia's own project
(D-0034). He wants its history without Claude's name, and the README to go on saying that he used it.

## Options

1. The same names as in the working repository.
2. Yahia's name alone in every commit, and the README's "How it was made" for Claude's part.
3. Everything in one commit by Yahia.

## Decision

Option 2, in the public copy. `tools/private/make_public_copy.py` makes Yahia the committer, leaves the co-author line out, and writes each
line of a message that named Claude another way: "the model" for the one that wrote the poems, "the rules" for `CLAUDE.md`. Each such line
was written by hand and read in its message. The copy is refused while a name, an address or a message still holds Claude's name, and the
refusal says which commit.

The files are not changed for this. The README says that Claude wrote the code, the tests, the records and the poems, working on Yahia's
instructions, and the records go on saying who decided and who found what. The working repository keeps both names.

## Why

- It is Yahia's project, and how its history is signed is his to say.
- Claude's part is told in the README in plain words, where a reader looks first. A committer field says less, and few people see it.

## Why not

- Option 1 is right for the working repository, where it says which agent made a change. In public it lists a tool beside a person.
- Option 3 hides how the project was made, mistakes and all, which is why the copy keeps its commits (D-0057).

## Revisit when

- Someone else commits to the project.
- A publisher or a university asks for a certain form of saying that AI was used (D-0018).
