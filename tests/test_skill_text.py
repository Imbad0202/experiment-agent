#!/usr/bin/env python3
"""Text checks: rules that later doc edits must not silently remove."""
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def read(name):
    return (REPO / name).read_text(encoding="utf-8")


class ValidateTextTest(unittest.TestCase):
    def test_template_has_no_editorial_column_or_old_rating(self):
        template = read("templates/output_formats.md")
        self.assertNotIn("Recommendation", template)
        self.assertNotIn("SOLID", template)
        self.assertIn("What to check", template)

    def test_guide_rates_a_clean_null(self):
        guide = read("references/statistical_interpretation_guide.md")
        self.assertNotIn("SOLID", guide)
        self.assertIn("A non-significant result also has a CI inside the effect bounds", guide)
        self.assertIn('Do not say "no effect"', guide)
        self.assertIn("all of it lies between -B and +B", guide)
        self.assertIn("it does not put a CI inside the bounds", guide)
        self.assertIn("highest level among the findings", guide)
        self.assertIn("a fallacy rated RED_FLAG", guide)


class RunModeTextTest(unittest.TestCase):
    def test_runner_asks_about_participant_data(self):
        runner = read("agents/code_runner_agent.md")
        self.assertIn("`participant_data` | Yes", runner)
        self.assertIn('Any "no" or "not sure" on the first two stops the run', runner)
        self.assertIn("Ask before you open any data file", runner)
        self.assertIn('Treat "not sure" as yes', runner)
        self.assertIn("do not open input data files at all", runner)
        self.assertIn("stop the run if it is not READY", runner)

    def test_participant_runs_report_metadata_only(self):
        runner = read("agents/code_runner_agent.md")
        self.assertIn("report the exit code, file names and sizes only", runner)
        self.assertIn("Do not read logs or output to monitor them", runner)
        self.assertIn("send stdout and stderr to a log file", runner)
        self.assertNotIn("paste what they choose", runner)

    def test_reruns_compare_participant_files_by_hash(self):
        protocol = read("references/reproducibility_protocol.md")
        self.assertIn("compare hash and size only", protocol)
        self.assertIn("can be re-run under the `participant_data` rules", protocol)

    def test_validate_asks_before_opening_a_result_file(self):
        self.assertIn("ask whether it holds row-level records from human participants", read("SKILL.md"))

    def test_safety_rule_matches_run_mode(self):
        skill = read("SKILL.md")
        self.assertIn("Never read raw participant data into the conversation", skill)
        self.assertNotIn("Never touch raw participant data", skill)
        self.assertNotIn("SOLID", skill)

    def test_manage_agent_safety_rule_matches_skill_wording(self):
        agent = read("agents/study_manager_agent.md")
        section = agent.split("## Safety Rules", 1)[1]
        rule_2 = section.split("\n2. ", 1)[1].split("\n3. ", 1)[0].strip()
        self.assertEqual(
            rule_2,
            "**Never read raw participant data into the conversation** "
            "— only track metadata (counts, rates, completion percentages). "
            "One exception: reading the study state artifact, as RESUME, "
            "PERSIST and status checks require, can load such data that it "
            "already holds. Never add more to it (see \"Participant data "
            "check\" under PERSIST).",
        )


class ParticipantDataCheckTest(unittest.TestCase):
    """#13: manage keeps participant data out of new artifact content."""

    # The full text, so that a changed condition fails in every file.
    CHECK = (
        "**Participant data check (do this first).** Before you decide whether the\n"
        "turn is state-changing, leave data about individual participants out of what\n"
        "you would add to the artifact: their words or answers, names, contact\n"
        "details, participant IDs, and individual scores. Study-level counts and\n"
        "problems with running the study may stay. Then decide from what is left. If\n"
        "nothing is left, do not write, even for a TRACK note or when in doubt. Each\n"
        "time you leave something out, tell the user what kind of data it was, without\n"
        "repeating it. If a required field would hold such data, such as a `study_id`\n"
        "that is a participant's ID, ask the user for another value before you write.\n"
        "The check covers new content only: update fields as usual, and do not remove\n"
        "or rewrite earlier entries because of it.\n"
    )
    # The state-changing turn rule in each file: (path, section start, section end)
    SECTIONS = (
        ("agents/study_manager_agent.md",
         "**State-changing turn rule:**", "## Safety Rules"),
        ("references/study_state_protocol.md",
         "\n## State-changing turn rule\n",
         "<!-- /INLINE-FROM-SPEC: State-changing turn rule -->"),
        ("docs/specs/2026-05-02-session-resume-design.md",
         "\n### State-changing turn rule\n",
         "<!-- /ALSO-INLINED-IN: State-changing turn rule -->"),
    )

    # The only text that may come before the check in each section.
    SYNC_COMMENTS = {
        "agents/study_manager_agent.md": "",
        "references/study_state_protocol.md":
            "<!-- INLINE-FROM-SPEC: State-changing turn rule -->\n"
            "<!-- spec source: docs/specs/2026-05-02-session-resume-design.md "
            '"State-changing turn rule" section -->',
        "docs/specs/2026-05-02-session-resume-design.md":
            "<!-- ALSO-INLINED-IN: references/study_state_protocol.md "
            '"State-changing turn rule" section -->',
    }

    def section(self, path, start, end):
        text = read(path)
        self.assertEqual(text.count(start), 1, path)
        rest = text.split(start, 1)[1]
        self.assertIn(end, rest, path)
        return rest.split(end, 1)[0]

    def test_same_check_comes_first_in_all_three_turn_rules(self):
        for path, start, end in self.SECTIONS:
            with self.subTest(path=path):
                section = self.section(path, start, end)
                self.assertEqual(section.count(self.CHECK), 1)
                before = section.split(self.CHECK, 1)[0]
                self.assertEqual(before.strip(), self.SYNC_COMMENTS[path])

    def test_same_participant_data_example_in_all_three_turn_rules(self):
        example = (
            '6. User reports data about a participant and nothing else ("P007 scored\n'
            '   82") → no write; tell the user what kind of data was left out (see\n'
            '   "Participant data check" above)\n'
        )
        for path, start, end in self.SECTIONS:
            with self.subTest(path=path):
                self.assertEqual(self.section(path, start, end).count(example), 1)

    def test_plan_checks_the_study_id_before_showing_it(self):
        plan = self.section("agents/study_manager_agent.md",
                            "### 1. PLAN", "### 2. ETHICS")
        check = (
            "If the study_id the user gives holds data about an individual participant\n"
            '(see "Participant data check" under PERSIST), ask for a different one without\n'
            "repeating it, before you show a slug or a path.\n"
        )
        self.assertEqual(plan.count(check), 1)
        for shown in ("Slug normalized to", "I'll store study state at"):
            self.assertLess(plan.index(check), plan.index(shown), shown)

    def test_resume_still_loads_the_full_context(self):
        # The whole list: PERSIST rewrites the file, so nothing may be skipped.
        resume = self.section("agents/study_manager_agent.md",
                              "**Build resume context:**\n\n",
                              "\n\nTake the current `ethics_status`")
        self.assertEqual(
            resume + "\n",
            "Read into your working memory:\n"
            "- All frontmatter (full)\n"
            "- Protocol Summary section (full)\n"
            "- Ethics Checklist Status YAML block (full — includes both the `items` list AND the `irb` block; both are required to derive `ethics_status` correctly)\n"
            "- `track_summary` block (full — all structured fields plus narrative if present)\n"
            "- The last 5 entries from TRACK Log `events` (NOT the full log; full log\n"
            "  stays on disk for audit — a multi-month study can accumulate hundreds\n"
            "  of events, which would blow context on every resume)\n",
        )

    def test_skill_rule_6_allows_the_artifact_read_only(self):
        rule_6 = next(line for line in read("SKILL.md").splitlines()
                      if line.startswith("| 6 | Never read raw participant data"))
        # The whole row, so that an added exception fails.
        self.assertEqual(
            rule_6,
            '| 6 | Never read raw participant data into the conversation '
            '— track metadata only (counts, rates). `run` can start the '
            "user's own script on such data after the checks in "
            '`agents/code_runner_agent.md`. `manage` can load such data '
            'when it reads a study state artifact that already holds it, '
            'and never adds more to the artifact (see "Participant data '
            'check" in `agents/study_manager_agent.md`) |',
        )


class HandoffTextTest(unittest.TestCase):
    def test_ars_guide_does_not_suggest_skipping_the_question(self):
        guide = read("references/ars_integration_guide.md")
        self.assertNotIn('skip "do you have experiment data?"', guide)
        self.assertNotIn("asks every run", guide)
        self.assertIn("Do not copy these values into an ARS passport", guide)
        for field in ("repro_lock", "planned_vs_executed", "negative_results", "known_limitations"):
            self.assertIn(field, guide)

    def test_readmes_agree_on_secondary_data(self):
        self.assertIn("For secondary data analysis, use `run` and `validate`", read("README.md"))
        self.assertIn("二次資料分析請用 `run` 和 `validate`", read("README.zh-TW.md"))


if __name__ == "__main__":
    unittest.main()
