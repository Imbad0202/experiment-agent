# Experiment Agent

A Claude Code skill for experiment execution, monitoring, statistical interpretation, and reproducibility verification.

## Skill Overview

| Skill | Purpose | Key Modes |
|-------|---------|-----------|
| `experiment-agent` v1.2.0 | Execute + monitor experiments | run, manage, validate, plan |

The skill is `SKILL.md` at the root of this repository. A session opened here does not load it by itself.

## Key Rules

- All anomaly detections are ADVISORY (user decides)
- Only execute user-specified commands, except `manage` mode's read-only study state checker (`scripts/check_study_state.py`)
- Never auto-retry, never auto-kill (except hard timeout)
- Statistical interpretation is descriptive, not editorial
- Ethics checklist items are hard gates for human studies; `run` mode's participant data questions are a hard gate too
- Participant rows stay out of the conversation in every mode

## Version Info
- **Version**: 1.2.0
- **Last Updated**: 2026-09-25
- **Author**: Cheng-I Wu
- **License**: CC-BY-NC 4.0
