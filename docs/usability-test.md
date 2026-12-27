# Test B — Beginner usability test

**English** | [简体中文](zh-CN/usability-test.md) | [日本語](ja/usability-test.md)

- Date: 2026-12-27
- Participant: "J", no previous experience with Vocalis Analyzer or VOCALOID
- Version: Windows app built from the release candidate
- Tasks: import a recording, analyze it, fix one note, add lyrics, export VSQX
- Method: tasks given one at a time; observer did not help

## Result
- All tasks were completed **without help**. Total time: about 40 minutes.
- About 25 minutes went into understanding the starting point: the participant
  did not know what input to use or what the app expected, and searched for an
  example before starting.
- Once an example recording was found, the full workflow (analyze, correct a
  note, lyrics, export) took about **15 minutes**.

## What this showed
The editing workflow itself is learnable without instructions, but a first-time
user lacks an entry point: there were no first-launch instructions (which the
project requirements ask for) and nothing to try without one's own recording.

## Changes made after the test
- **Help → Getting Started (F1):** short guide to the five steps and what an
  isolated vocal is; opens automatically on the first launch.
- **Help → Open Demo Recording:** loads a test recording so new users can try
  every step immediately.
- The first hint in the main window now points to both.