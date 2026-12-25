# Working rules for Khalīl

These rules are for any agent (Claude, Codex or another) and any person working in this repository. Each one comes from a real mistake in `docs/problems/PROBLEMS.md`. The principles behind them are in `docs/PRINCIPLES.md`.

## Before you start

- Read `README.md`, the problem index at the top of `docs/problems/PROBLEMS.md`, and `docs/decisions/README.md`. Don't reopen a recorded decision without new evidence, and don't repeat a recorded problem.
- Run `python tools/check.py`. Everything should pass or skip with a reason.

## How to work

1. **Evidence first.** Don't name a cause without the error output, the log or the measurement. If you don't have it, ask for it, or say the cause is not known yet. A confident guess cost a Kaggle round trip once (P-0009).
2. **Count before you claim.** Any statement about data is counted in that data first, and the count goes next to the statement with its date. If it cannot be counted mechanically, say who must check it (P-0003).
3. **Try the smallest configuration before "does not fit" or "does not work".** For memory, that means microbatch 1 (P-0012).
4. **Test where it will run:** the target's exact versions and its platform (Windows for the laptop), from a fresh checkout. Make sure the test still contains whatever triggers the problem. Never claim something works on a platform you have not run it on (P-0008, P-0017, P-0019).
5. **Replay the original mistake.** Every guard needs a negative test that reproduces the original mistake exactly: same file, same place, same form. Before relying on a check, see it pass with the fix and fail with the fix removed. Break it with `python tools/break_test.py`, which works on a copy, never by hand in the working tree (P-0072). A test written to suit the guard proves nothing (P-0016), and a check that has never been run may not be able to pass at all (P-0018).
6. **Run the loop for every problem.** Identify, diagnose, design, push through, never again. Add the entry to `docs/problems/PROBLEMS.md` before or with the fix, including your own mistakes. An entry is closed only once its guard exists. Guard the class of the mistake, not only the instance: ask where else the same root cause could strike (P-0012, P-0019).
7. **Record every decision that someone could reasonably question later:** context, options, decision, why, why not, and when to revisit it, in `docs/decisions/` (P-0015). Small reversible choices stay in the commit message.
8. **Append to the history.** Add a dated line to `docs/history/HISTORY.md` for every event worth knowing later. Never edit old lines; add a correction line instead. The check refuses rewrites (P-0015).
9. **Measure, don't estimate twice.** Write an estimate before the work and the actual after it, in `docs/measurements/estimates.md`.
10. **Reuse before you build.** Check `docs/PRIOR_ART.md` and search for existing papers, code and data first. Record what you adopted or skipped, and why.
11. **Right-size the work.** Make the smallest change that removes the cause, and never a fix without a guard. If something feels like a framework, it probably isn't needed yet.
12. **Be transparent.** Say what you did, what you did not do, and what you don't know. Mark any reconstructed or retroactive record as such.
13. **Hand over the exact thing.** When you ask Yahia to do something, give him the exact file (send it) and the exact steps. Never just name the task (P-0020). Every request lives in `docs/handoffs/README.md` with its file, commands or question and numbered steps: list what you need from Yahia only from its open entries, and send their files with the request.
14. **Bound every wait.** Anything that waits (a subprocess, a download, a lock) has a time limit in proportion to its normal duration. Reaching the limit stops everything it started and says so (P-0021).
15. **Read times and numbers, never type them.** Take every time from the clock or from the evidence (a report, a commit, a log) and every number from its source, and say where it came from. Write an end time with the same command that reads the clock, never ahead of the event; `python tools/stamp.py` writes history lines, estimates and problem entries with `{now}` and refuses a typed time later than the clock (P-0001, P-0024). A time quoted in prose comes from `python tools/stamp.py now`, and a UTC time from a log or `date -u` goes through `python tools/stamp.py now <HH:MM>Z` (P-0044).
16. **Stop a process by the PID it recorded.** A program that may run in the background writes its PID to a file while it runs; stop it with that PID. Never stop by a `pgrep -f`/`pkill -f` pattern: the pattern also matches the shell running the command (P-0038).

## Repository facts

- Files are byte-exact: `.gitattributes` turns off line-ending conversion, and the manifest and fixtures are checked by SHA-256 (D-0003). Never reformat a fixture by hand; change its generator in `tools/design/` (P-0001).
- `Poetry/` (the Shawqi transcriptions) and the two original notebooks stay out of Git (D-0002).
- The Kaggle notebooks are generated: edit `tools/notebooks/build_kaggle_smoke.py` or `build_kaggle_survey.py`, then rebuild (D-0017). The survey notebook embeds the package, so rebuild it after any change under `src/`; `check:notebook-build` fails until you do.
- Commits are authored as Yahia and committed by the agent that made them, so `git log --format=fuller` shows both (D-0018). The public copy's commits carry Yahia's name alone (D-0059): write a message without Claude's name, or give each line that has it another wording in `tools/private/messages.txt` before that commit is first pushed there. The copy is refused while one is left.
- Run `python tools/check.py` before every commit, and add `--notebook` when the notebook or its tools change. CI runs both on every push to `main`. After every push, `python tools/ci_status.py <commit>` says whether CI ran and why not: GitHub stops runs that the account's Actions limit does not cover, and they fail in seconds (P-0059).
- Enable the pre-commit hook once per clone, `git config core.hooksPath tools/hooks`: it refuses a commit while `tools/check.py` fails (P-0035).
- A test that needs torch runs only in CI's notebook job, on Kaggle's pins. Run it in a local copy of that environment (`pip install -r tools/requirements-checks.txt -r tools/notebooks/requirements-kaggle-2026-12-22.txt`) before pushing (P-0034). The smoke notebook's test uninstalls torchao from the environment it runs in, so reinstall the pins whenever `check:environment-pins` says the copy drifted (P-0037).
- The studio (`python -m arabic_poetry.studio`, D-0052) asks any model (D-0058): the services, the names and the prices are in `configs/external/models.yaml`, the request in `generation/poet.py`, and each service's form in `generation/doors.py`. It needs PyYAML, and the anthropic package for Claude's models. Fanar's part (`--model fanar`, D-0039) runs in the environment from `tools/studio/requirements-studio.txt`: transformers 4.51.3 for its remote code, and CAMeL Tools for the readings. Its page, `src/arabic_poetry/studio/static/`, is ported from the Design canvas «Khalīl — poem studio»; it builds the page with `textContent` only, never markup from the server.
- Khalīl is a personal project (D-0034): no formal rule sign-off, independent reader or rater panels, or consent workflow. Yahia's friend, who knows ʿarūḍ, checks results informally, and every report says so. The study protocol in `docs/design/` stays as the reference for a formal study later.
- The working repository is private, and how a session reaches it is in `tools/private/account.md`. A copy that could be public is made by `python tools/private/make_public_copy.py <new folder>` and never by hand (D-0057): what belongs to Yahia or his friend alone goes into the files it leaves out, `docs/handoffs/README.md`, `docs/history/` and `tools/private/`, and nowhere else.
