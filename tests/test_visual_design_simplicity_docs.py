"""SDD v2 0.2.0 ideas adopted into artel: design visuals and simplicity rules.

Not a behaviour test: these are prompts, and there is no code path to exercise. The contract
has three parts, and a phrase dropped from one side drifts silently in review.

**The vision carries required visual representations.** An architectural-size ticket's design
artifact is `vision.md`; it always carries an architecture `flowchart`, a data-model `erDiagram`
and a data-flow `flowchart`, plus wireframes when the change has a user-facing surface. A
`Standard — no deviations.` section does not waive its diagram.

**Simplicity reaches every planning, execution and review seat.** The advisor already carried
it; the planner, task-planner and implementer now plan and write the smallest complete change,
the fix pass prefers removal or reuse and calls out a fix that adds a layer or option, and the
reviewer's plan review and code review flag speculative complexity.

**The reviewer calibrates its verdict and escalates design decisions.** Only open
Blocking/Important findings or an unmet acceptance criterion make a review `Needs fixes`; a
finding whose smallest fix needs a design change is marked for the deviation-protocol
escalation instead of being fixed quietly.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

VISION_WRITER = 'agents/artel-vision-writer.md'
VISION_SKILL = 'skills/artel-generate-vision/SKILL.md'
PLANNER = 'agents/artel-planner.md'
TASK_PLANNER = 'agents/artel-task-planner.md'
IMPLEMENTER = 'agents/artel-implementer.md'
REVIEWER = 'agents/artel-reviewer.md'
RUN_REVIEWER = 'skills/artel-run-reviewer/SKILL.md'
REFERENCE = 'docs/skills-reference.md'


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def flat(rel):
    """`rel` with whitespace runs collapsed, so re-wrapping a paragraph never breaks a pin."""
    return re.sub(r'\s+', ' ', read(rel))


def between(text, start, end):
    """The slice of `text` from `start` up to the next `end`, or to the end of the text."""
    i = text.index(start)
    j = text.find(end, i + len(start))
    return text[i:] if j == -1 else text[i:j]


class TestVisionVisualRepresentations(unittest.TestCase):
    """An architectural vision shows its important parts visually, in the section they serve."""

    def setUp(self):
        self.agent = flat(VISION_WRITER)
        self.contract = between(self.agent, '## Section contract', '## Workflow')

    def test_the_rule_is_required_not_an_offer(self):
        for phrase in ('**Visual representations are required.**',
                       'the design artifact for an architectural change',
                       'carries the design\'s important parts visually before the checkpoint',
                       'keeps these diagrams inline in the section they serve'):
            self.assertIn(phrase, self.contract)

    def test_architecture_data_flow_and_data_model_are_always_named(self):
        for phrase in ('**Section 1 — architecture:** a `mermaid` `flowchart` of components,'
                       ' boundaries and dependencies',
                       '**Section 2 — data model:** a `mermaid` `erDiagram` of entities,'
                       ' attributes and relationships',
                       '**Section 4 — data flow and wireframes:** a `mermaid` `flowchart` of'
                       ' how data moves through components, stores and external systems'):
            self.assertIn(phrase, self.contract)

    def test_wireframes_follow_a_user_facing_surface(self):
        for phrase in ('wireframes (screens, layouts, states) when the change has a'
                       ' user-facing surface',
                       'a `design/` image or Figma frame when one shows it',
                       'otherwise a compact monospace block',
                       'With no user-facing surface, Section 4 says why wireframes do not'
                       ' apply'):
            self.assertIn(phrase, self.contract)

    def test_a_standard_section_keeps_its_diagram(self):
        self.assertIn('A section closed as `Standard — no deviations.` still carries its'
                      ' required diagram: the diagram describes this change, not a deviation'
                      ' from repository defaults.', self.contract)

    def test_the_numbered_sections_carry_the_diagrams(self):
        s1 = between(self.contract, '1. **Architecture & module placement**',
                     '2. **Data model & storage**')
        self.assertIn('architecture `mermaid` `flowchart`', s1)
        s2 = between(self.contract, '2. **Data model & storage**',
                     '3. **API & backend surface**')
        self.assertIn('data-model `mermaid` `erDiagram`', s2)
        s4 = between(self.contract, '4. **Workflows & UX states**',
                     '5. **Security & privacy**')
        self.assertIn('data-flow `mermaid` `flowchart`', s4)
        self.assertIn('wireframes (or the reason they do not apply)', s4)

    def test_the_skill_dispatch_asks_for_the_visuals(self):
        prompt = between(flat(VISION_SKILL), '## Execute', '## Important Rules')
        self.assertIn('including the required diagrams and wireframes', prompt)
        notes = between(flat(REFERENCE), '### generate-vision', '### researcher')
        self.assertIn('required visual representations', notes)
        self.assertIn('architecture `mermaid` `flowchart`', notes)
        self.assertIn('data-model `erDiagram`', notes)
        self.assertIn('user-facing surface', notes)


class TestSimplicityRules(unittest.TestCase):
    """The simplest complete change is the default at every planning and execution seat."""

    def test_the_planner_plans_the_simplest_complete_change(self):
        text = flat(PLANNER)
        for phrase in ('**Simplest complete change.**',
                       'Plan the smallest complete change that meets the PRD and vision',
                       'reuse existing symbols, helpers, patterns and dependencies first',
                       'prefer removing code over adding it',
                       'Do not plan options, abstractions or defensive code that no requirement'
                       ' needs',
                       'extract an abstraction when a third similar case appears, not before'):
            self.assertIn(phrase, text)

    def test_the_task_planner_keeps_each_task_the_smallest_deliverable(self):
        text = flat(TASK_PLANNER)
        for phrase in ('**Simplest complete change.**',
                       'Each task is the smallest independently verifiable deliverable that'
                       ' meets the plan',
                       'reuse existing symbols, helpers, patterns and dependencies first',
                       'prefer removing code over adding it',
                       'Do not plan options, abstractions or defensive code that no requirement'
                       ' needs',
                       'extract an abstraction when a third similar case appears, not before'):
            self.assertIn(phrase, text)

    def test_the_implementer_prefers_the_simple_solution(self):
        text = flat(IMPLEMENTER)
        for phrase in ('**Prefer the simple solution**',
                       'make the smallest complete change that solves the task',
                       'reuse existing symbols, helpers and patterns first',
                       'remove code before you add code',
                       'Do not add options, abstractions or defensive code that no requirement'
                       ' needs',
                       'extract an abstraction when a third similar case appears, not before'):
            self.assertIn(phrase, text)

    def test_the_fix_pass_is_smallest_and_escalates_design_changes(self):
        text = flat(IMPLEMENTER)
        for phrase in ('Every fix-section fix is the smallest complete change',
                       'a behavioural row starts with its failing test',
                       'A fix that adds a layer, option or abstraction needs a root-cause check'
                       ' first',
                       'needs a design change, a new interface or more scope is a Major'
                       ' deviation',
                       'not a fix'):
            self.assertIn(phrase, text)

    def test_the_reference_states_the_rule_for_the_writers(self):
        planner = between(flat(REFERENCE), '### planner', '### tasklist')
        self.assertIn('simplest complete change', planner)
        tasklist = between(flat(REFERENCE), '### tasklist', '### generate-tasklist')
        self.assertIn('smallest independently verifiable', tasklist)
        implementer = between(flat(REFERENCE), '### implementer', '### inner-loop')
        self.assertIn('simple solution', implementer)


class TestReviewerSimplicityAndCalibration(unittest.TestCase):
    """The reviewer grades simplicity and says which findings can hold a verdict open."""

    def setUp(self):
        self.agent = flat(REVIEWER)
        self.plan = between(self.agent, '## Plan review', '## Review focus')
        self.focus = between(self.agent, '## Review focus', '## Review lenses')

    def test_plan_review_has_a_simplicity_point_of_its_own(self):
        for phrase in ('### The nine points', '8. **Simplicity.**',
                       'The plan is the smallest complete change that meets the PRD and vision',
                       'avoidable complexity, duplicated logic, speculative abstractions, unused'
                       ' options and defensive code that no requirement needs',
                       'name the simpler option', '9. **Scope.**'):
            self.assertIn(phrase, self.plan)

    def test_run_reviewer_grades_the_nine_points(self):
        self.assertIn('grade the nine points', flat(RUN_REVIEWER))
        notes = between(flat(REFERENCE), '### run-reviewer', '### qa')
        self.assertIn('nine points', notes)

    def test_code_review_flags_avoidable_complexity(self):
        for phrase in ('**Simplicity**',
                       'the change is the smallest complete solution',
                       'avoidable complexity, duplicated logic, speculative abstractions, unused'
                       ' options and defensive code that no requirement needs',
                       'as **Important** (or **Warning** in standalone)',
                       'name the simpler option'):
            self.assertIn(phrase, self.focus)

    def test_only_blocking_or_important_findings_hold_a_verdict_open(self):
        for phrase in ('**Severity decides the verdict.**',
                       'Only open Blocking/Critical or Important/Warning findings, or an unmet'
                       ' acceptance criterion, make a review `Needs fixes`',
                       'a Minor, Nice-to-have or Suggestion finding alone never does',
                       'record it for the user to decide'):
            self.assertIn(phrase, self.focus)

    def test_a_fix_that_needs_a_design_decision_is_called_out(self):
        for phrase in ('**A fix that needs a design decision is called out.**',
                       'needs a design change, a new interface, or more scope',
                       'Needs design decision — <what>',
                       'Major deviation',
                       'the orchestrator escalates'):
            self.assertIn(phrase, self.focus)


if __name__ == '__main__':
    unittest.main()
