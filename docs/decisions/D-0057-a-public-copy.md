# D-0057: What goes public is a copy with the same commits, without the files and words that are private

- Status: accepted for how the copy is made; whether it is published is Yahia's to say (H-025)
- Date: 24 December 2026
- Decided by: Claude, with Yahia's permission to choose; publishing waits for his answer
- Recorded: 24 December 2026, before anything was published

## Context

Khalīl is Yahia's own project (D-0034), and people can judge it only if they can open it. The working repository is private, and it holds
things that are no stranger's business: the requests to Yahia with the messages for his friend, a day-by-day timeline, the friend's
notes as he wrote them, and an account name that Yahia has given up. That name is in the author's address of every commit, so a
change to today's files would not take it away. GitHub also runs a public repository's checks for free, which this one is waiting
for (P-0059).

## Options

1. Make the working repository public as it is.
2. Take the private files out of it, and make it public.
3. A second repository with today's files in one commit.
4. A second repository with every commit again, made without the private files and words.
5. Show the page only, by its link.

## Decision

Option 4. `tools/private/make_public_copy.py` makes it with git-filter-repo from the working repository:

- **left out of every commit**: the register of requests (`docs/handoffs/README.md`), the timeline (`docs/history/`), the friend's marks as
  he sent them, and `tools/private/`;
- **replaced in every file, message and address**: the account's old name, and the friend's notes where a report quotes them;
- **then searched**: every version of every file, every message and every address, for mail addresses, phone numbers, keys, home folders
  and whatever else is Yahia's own. One find stops the copy and names the file.

The same commits give the same copy, so a later one continues it and can be pushed on top. Work goes on in the private repository. The
checks run in both: in the copy, what needs a private file is skipped and says so.

## Why

- The commits show how the project was made, mistakes and all, which one commit with everything in it would hide.
- What is private is decided once, in one place, and a machine looks for it each time.

## Why not

- Option 1 shows all of it.
- Option 2 leaves everything in the old commits, where anyone can read it.
- Option 3 is as safe as option 4 and tells a reader nothing about how the work went.
- Option 5 costs nothing and can be done as well: the page is ready.

## Revisit when

- Someone else joins the work.
- Something private turns up that the search did not know: it is added to the search, and the copy is made and pushed again.

## Amended 25 December 2026

Yahia made the repository, `unknownyahia/khalil-arabic-poetry`, and the copy goes there. Before its first push two things were added to what
the copy changes: the commits carry his name alone (D-0059), and where a record quotes what he typed in a chat, the copy says it in plain
words (P-0095).
