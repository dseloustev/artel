"""Every batched question gate asks one question at a time.

A `question` tool call carries exactly one question; the answer is read before the next question
is prepared. Where an agent is the questioner the answer is followed by a fresh dispatch that
re-evaluates what remains. This pins the rule in every gate that used to ask several at once and
keeps the old batch spellings from creeping back.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def flat(rel):
    return ' '.join(read(rel).split())


class TestThePRDInterview(unittest.TestCase):

    SKILL = 'skills/artel-analysis/SKILL.md'
    AGENT = 'agents/artel-analyst.md'

    def test_the_skill_asks_one_question_per_call(self):
        text = flat(self.SKILL)
        for phrase in ('one question entry per call',
                       "append this question and the user's answer",
                       're-evaluate the remaining branches',
                       'return the next single question'):
            self.assertIn(phrase, text)

    def test_the_analyst_re_evaluates_after_each_answer(self):
        text = flat(self.AGENT)
        for phrase in ('**One question at a time.**',
                       'Return exactly one question',
                       'After each answer re-evaluate the tree',
                       'Never ask a question an earlier answer has settled or made moot',
                       'return the first of them as the next single question',
                       'every earlier question and its answer'):
            self.assertIn(phrase, text)

    def test_the_batch_wording_is_gone(self):
        for rel in (self.SKILL, self.AGENT):
            for stale in ('FIRST batch of at most 4', 'Batches of ≤4',
                          'MORE_QUESTIONS_PENDING', 'LAST_BATCH',
                          "append this batch and the user's answers",
                          'every earlier batch and its answers'):
                self.assertNotIn(stale, flat(rel), rel)


class TestTheVisionQuestions(unittest.TestCase):

    SKILL = 'skills/artel-generate-vision/SKILL.md'
    AGENT = 'agents/artel-vision-writer.md'

    def test_the_skill_asks_one_at_a_time(self):
        text = flat(self.SKILL)
        for phrase in ('one question entry per call',
                       'Resolve this question against the answer, re-evaluate the remaining'
                       ' clarifying questions'):
            self.assertIn(phrase, text)
        for stale in ('≤4 per call', 'as two calls', 'numbered list of clarifying questions'):
            self.assertNotIn(stale, text)

    def test_the_writer_resolves_and_asks_the_next(self):
        text = flat(self.AGENT)
        for phrase in ('### Step 1b — Resolve an answer and ask the next question',
                       'return the next single question in Step 1\'s format',
                       're-evaluate the remaining clarifying questions'):
            self.assertIn(phrase, text)


class TestTheTasklistQuestions(unittest.TestCase):

    SKILL = 'skills/artel-generate-tasklist/SKILL.md'
    AGENT = 'agents/artel-tasklist-writer.md'

    def test_the_skill_loops_one_question_at_a_time(self):
        text = flat(self.SKILL)
        for phrase in ('one question entry per call',
                       'Repeat for each returned question until `NO_QUESTIONS`',
                       'a question an earlier answer settled or made moot is never asked'):
            self.assertIn(phrase, text)
        for stale in ('For 1–4 questions', 'combine into one free-text question',
                      'A numbered list of clarifying questions'):
            self.assertNotIn(stale, text)

    def test_the_writer_resolves_and_asks_the_next(self):
        text = flat(self.AGENT)
        for phrase in ('### Step 1c — Resolve an answer and ask the next question',
                       'return the next single question in Step 1\'s format',
                       'drop any the answer settled or made moot'):
            self.assertIn(phrase, text)


class TestTheQuestionMode(unittest.TestCase):

    SKILL = 'skills/artel-researcher/SKILL.md'
    AGENT = 'agents/artel-researcher.md'

    def test_question_mode_asks_one_at_a_time(self):
        text = flat(self.SKILL)
        for phrase in ('Repeat until the agent returns `NO_QUESTIONS`',
                       'one question entry per call',
                       'return the next single question (same format as Step 1)'):
            self.assertIn(phrase, text)
        for stale in ('present the returned questions via the `question` tool — at most four',
                      'each with a proposed answer'):
            self.assertNotIn(stale, text)

    def test_the_agent_resolves_and_asks_the_next(self):
        text = flat(self.AGENT)
        for phrase in ('Between Step 1 and Step 2 (the question-mode continuation)',
                       'return the next single question in Step 1\'s format'):
            self.assertIn(phrase, text)


class TestTheInlineGates(unittest.TestCase):

    CASES = (
        ('skills/artel-setup/SKILL.md',
         ('Ask one question per `question` tool call', 're-asks that question'),
         ('≤4 questions per round', 'in the same round')),
        ('skills/artel-figma-analysis/SKILL.md',
         ('one finding per `question` tool call', 'reading each answer before the next question'),
         ('≤4 findings per call',)),
        ('skills/artel-acceptance/SKILL.md',
         ('one question per call', 'Read each answer before preparing the next question'),
         ('batch them',)),
        ('skills/artel-issue-draft/SKILL.md',
         ('one `question` per call, highest-ranked first, at most four',
          'Read each answer before preparing the next question'),
         ('four highest-ranked open gaps', 'One round of the `question` tool per invocation')),
        ('skills/artel-dartdoc/SKILL.md',
         ('one `question` tool call at a time', 'each answer read before the next question'),
         ('batched into a single round',)),
        ('skills/artel-tasks/SKILL.md',
         ('one field per `question` call', 'Read each answer before preparing the next question'),
         ('in one `question` tool call, one entry each',)),
        ('skills/artel-feature-development/heads/full.md',
         ('one `question` tool call per entry', 'reading each answer before the next entry',
          'Then present the approval question in one `question` tool call'),
         ('Present via the `question` tool in one interaction',
          'skip the `question` tool call — treat every')),
    )

    def test_each_gate_asks_one_at_a_time(self):
        for rel, wanted, stale in self.CASES:
            with self.subTest(rel=rel):
                text = flat(rel)
                for phrase in wanted:
                    self.assertIn(phrase, text)
                for phrase in stale:
                    self.assertNotIn(phrase, text)

    def test_the_reference_and_guides_state_the_rule(self):
        reference = flat('docs/skills-reference.md')
        for phrase in ('one question per call', 'one at a time', 'one finding at a time',
                       'up to four gaps, one question per call'):
            self.assertIn(phrase, reference)
        for stale in ('≤4 questions per round', 'in batches of up to 4 questions',
                      '≤4 questions', '≤4 findings per call', '≤ 6 questions, batched',
                      'a single batched round'):
            self.assertNotIn(stale, reference)
        self.assertIn('one question at a time', flat('docs/workflow-guide.md'))
        self.assertIn('one question at a time', flat('docs/testing-flutter.md'))
        self.assertIn('asks every `Status: open` entry one at a time',
                      flat('docs/autonomous-run.md'))


class TestEveryQuestionHasADiagram(unittest.TestCase):
    """Every interview and clarification question carries a diagram in its question text."""

    def test_the_shared_contract_states_the_rule(self):
        contract = flat('docs/opencode.md')
        for phrase in ('Every question a gate asks the user carries a diagram in its question text',
                       'a flow, structure or chart sketch is a `mermaid` block',
                       'kept small (about 12 nodes)',
                       'never omitted because a question looks non-visual',
                       'sits at the top of the question text, above the options',
                       'name it beside the diagram and still draw the diagram',
                       'A gate confirmation (Approve, Overwrite, Abort) is a decision, not a'
                       ' question'):
            self.assertIn(phrase, contract)

    def test_question_producers_carry_their_diagram_rule(self):
        cases = (
            ('agents/artel-analyst.md',
             '- **A diagram on every question, in the question text.**'),
            ('agents/artel-vision-writer.md',
             '**A diagram on every question, in the question text.**'),
            ('agents/artel-tasklist-writer.md',
             '**A diagram on every question, in the question text.**'),
            ('agents/artel-researcher.md', '**A diagram on every question.**'),
            ('agents/artel-figma-analyst.md', "then the finding's sketch on the next lines"),
            ('skills/artel-analysis/SKILL.md',
             "The question's diagram travels in the question text unchanged"),
            ('skills/artel-generate-vision/SKILL.md',
             "The question's diagram travels in the question text unchanged"),
            ('skills/artel-generate-tasklist/SKILL.md',
             "The question's diagram travels in the question text unchanged"),
            ('skills/artel-researcher/SKILL.md',
             "The question's diagram travels in the question text unchanged"),
            ('skills/artel-figma-analysis/SKILL.md', "Each question carries the finding's sketch"),
            ('skills/artel-setup/SKILL.md', 'Every question carries a diagram in its question text'),
            ('skills/artel-acceptance/SKILL.md', 'Every question carries a compact diagram'),
            ('skills/artel-issue-draft/SKILL.md',
             "Each gap's question carries a compact diagram"),
            ('skills/artel-dartdoc/SKILL.md',
             "Every question carries a compact diagram of the contract's shape"),
            ('skills/artel-tasks/SKILL.md', 'Each field question carries a compact diagram'),
            ('skills/artel-feature-development/heads/full.md',
             "Each entry's question carries its **Sketch** line"),
            ('skills/artel-planner/SKILL.md', 'the **Sketch:** line that every question carries'),
            ('skills/artel-tasklist/SKILL.md', 'with its **Sketch:** line'),
            ('agents/artel-task-planner.md', 'and its **Sketch:** line'),
            ('docs/autonomous-run.md', '- **Sketch:**'),
        )
        for rel, needle in cases:
            with self.subTest(rel=rel):
                self.assertIn(needle, flat(rel))
        for rel in ('skills/artel-setup/SKILL.md', 'skills/artel-acceptance/SKILL.md',
                    'skills/artel-issue-draft/SKILL.md', 'skills/artel-dartdoc/SKILL.md',
                    'skills/artel-tasks/SKILL.md', 'skills/artel-figma-analysis/SKILL.md',
                    'agents/artel-tasklist-writer.md', 'agents/artel-researcher.md',
                    'agents/artel-figma-analyst.md'):
            self.assertIn('opencode.md', flat(rel), rel)

    def test_the_old_visual_only_wording_is_gone(self):
        for rel in ('agents/artel-analyst.md', 'agents/artel-vision-writer.md',
                    'skills/artel-analysis/SKILL.md', 'skills/artel-generate-vision/SKILL.md',
                    'docs/skills-reference.md'):
            text = flat(rel)
            for stale in ('Only on a single-choice question',
                          'never on a question that is not visual',
                          'Sketches go on single-choice questions only',
                          'on single-choice questions only',
                          'only when the ticket has no `DESIGN_ANALYZED` design analysis',
                          'Options that differ in a name or a number get none',
                          'Sketches, not `preview` fields'):
                self.assertNotIn(stale, text, rel)


if __name__ == '__main__':
    unittest.main()
