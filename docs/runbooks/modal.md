# Running a job on Modal's B200 (D-0022)

Only for a run that does not fit Kaggle's quota and the calendar (D-0005). Every gate of D-0022 comes first. The app is
`tools/modal/khalil_modal.py`; it was built and its plan tested without a Modal account, and it has not run on Modal yet.

## Once

1. Create the Modal account. In the workspace settings, set the spend limit so that nothing is charged beyond the free
   credit (D-0022, gate 6).
2. On the machine that launches jobs: `pip install modal==1.7.1`, then `modal token new`.

## For each job

1. Write the job spec `tools/modal/jobs/<name>.yaml`:

   ```yaml
   name: <name>
   gpu: B200
   estimate_minutes: <from measured throughput>
   models: [configs/models/<model>.yaml]
   command: [train, --config, <config>, --splits, /store/<split package>, --out, /store/out/<name>,
             --env, configs/hardware/accelerator-study.yaml]
   ```

   Write the estimate row in `docs/measurements/estimates.md` with the day's price (gate 6). The hardware profile
   `configs/hardware/accelerator-study.yaml` does not exist yet: it is written with measured values when the B200
   profile is qualified, as `kaggle-t4x2.yaml` was (08 §6).
2. CI is green for the exact commit, and a short run of the same job passed on Kaggle's T4s (gate 1).
3. Put the published packages the command reads into the store Volume:
   `modal volume put khalil-store <local store>/artifacts /artifacts`.
4. Fill the models Volume and check every digest (CPU, cents):
   `modal run tools/modal/khalil_modal.py --job tools/modal/jobs/<name>.yaml --step upload`.
5. Dry run, the same command stopped after its preflight (CPU, cents):
   `modal run tools/modal/khalil_modal.py --job tools/modal/jobs/<name>.yaml --step dry_run`.
   It must print `{"ok": true, ...}`.
6. Run on the B200 (time limit 1.25 × the estimate, one container, no retries, exits when done):
   `modal run tools/modal/khalil_modal.py --job tools/modal/jobs/<name>.yaml --step run`.
7. Fetch the outputs: `modal volume get khalil-store /out/<name> <local folder>`, then write the actual time and cost
   next to the estimate.
