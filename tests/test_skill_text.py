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

    START = "**Participant data check (do this first).**"
    END = "or rewrite earlier entries because of it.\n"
    # The state-changing turn rule in each file: (path, section start, section end)
    SECTIONS = (
        ("agents/study_manager_agent.md",
         "**State-changing turn rule:**", "## Safety Rules"),
        ("references/study_state_protocol.md",
         "<!-- INLINE-FROM-SPEC: State-changing turn rule -->",
         "<!-- /INLINE-FROM-SPEC: State-changing turn rule -->"),
        ("docs/specs/2026-05-02-session-resume-design.md",
         "### State-changing turn rule",
         "<!-- /ALSO-INLINED-IN: State-changing turn rule -->"),
    )

    def section(self, path, start, end):
        text = read(path)
        self.assertEqual(text.count(start), 1, path)
        return text.split(start, 1)[1].split(end, 1)[0]

    def check_text(self, path, start, end):
        section = self.section(path, start, end)
        self.assertEqual(section.count(self.START), 1, path)
        self.assertIn(self.END, section, path)
        body = section.split(self.START, 1)[1].split(self.END, 1)[0]
        # The check comes before the list that decides whether to write.
        self.assertLess(section.index(self.START),
                        section.index("The user provides a new fact"), path)
        return body

    def test_same_check_in_all_three_state_changing_turn_rules(self):
        bodies = [self.check_text(*s) for s in self.SECTIONS]
        self.assertEqual(bodies[0], bodies[1])
        self.assertEqual(bodies[0], bodies[2])

    def test_check_covers_the_cases_that_conflict_with_other_rules(self):
        body = " ".join(self.check_text(*self.SECTIONS[0]).split())
        for part in (
            "Then decide from what is left.",
            "do not write, even for a TRACK note or when in doubt",
            "tell the user what kind of data it was, without repeating it",
            "ask the user for another value before you write",
            "covers new content only: update fields as usual",
        ):
            self.assertIn(part, body)

    def test_resume_still_loads_the_full_context(self):
        resume = self.section("agents/study_manager_agent.md",
                              "**Build resume context:**",
                              "**Confirm to user (one line):**")
        for part in (
            "- All frontmatter (full)",
            "- Protocol Summary section (full)",
            "- Ethics Checklist Status YAML block (full",
            "- `track_summary` block (full",
            "- The last 5 entries from TRACK Log `events` (NOT the full log",
        ):
            self.assertIn(part, resume)

    def test_skill_rule_6_allows_the_artifact_read_only(self):
        skill = read("SKILL.md")
        rule_6 = next(line for line in skill.splitlines()
                      if line.startswith("| 6 | Never read raw participant data"))
        self.assertIn("reads a study state artifact that already holds it", rule_6)
        self.assertIn("never adds more to the artifact", rule_6)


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
