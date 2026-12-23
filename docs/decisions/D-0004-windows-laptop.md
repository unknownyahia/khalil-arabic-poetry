# D-0004: Do the development work on the Windows laptop, not the Mac

- Status: accepted
- Date: 22 December 2026, between the laptop check (shared at 11:43) and the first commit (18:42)
- Decided by: Yahia: everything is done on the Windows laptop
- Recorded: 23 December 2026, retroactively (P-0015)

## Context

The project started in `Downloads/NLP` on Yahia's Mac. Yahia asked how long training would take on the Mac and then pointed to a Windows laptop he considered better: an HP Spectre x360 with an Intel Core Ultra 7 155H, Intel Arc graphics and 16 GB of shared memory.

## Options

1. The Windows laptop for everything (chosen).
2. The Mac.
3. Both, as the task requires.

## Decision

Option 1. The design gained the `xpu-windows` profile (08 §6), with PyTorch's `xpu` device for Intel Arc. Training on GPUs later moved to the cloud (D-0005), so the laptop is the development and control machine.

## Why

Yahia judged the laptop faster. Using one machine avoids two setups drifting apart.

## Why not

- The Mac: slower in Yahia's comparison. The numbers from that comparison were not recorded (P-0015).
- Both: twice the setup, with two environments to keep identical.

## Revisit when

The laptop is unavailable. It is shared (P-0007). Also revisit if a required package (CAMeL Tools first) does not install on Windows, or if the `xpu` device fails qualification. The design requires those checks before the profile is used.
