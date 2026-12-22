"""Gate-7 review advisor: `scripts/review_advisor.py` and its contract wiring.

The advisor decision record is validated against the open `## Code Review Fixes` tasks of
the current review round; `apply` marks deferred/rejected boxes checked and keeps the reason.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts' / 'review_advisor.py'

TASKLIST = (
    '# Tasklist — PROJ-1\n'
    '\n'
    '## Code Review Fixes\n'
    '\n'
    '### review-r2\n'
    '- [ ] **Task 4 (Blocking): guard the boundary**\n'
    '  - Reject empty input before use.\n'
    '  - Acceptance criteria:\n'
    '    - empty input is rejected\n'
    '- [ ] **Task 5 (Important): rename the helper**\n'
    '  - Use a descriptive name.\n'
    '  - Acceptance criteria:\n'
    '    - the helper has a descriptive name\n'
    '- [ ] **Task 6 (Important): add a debug log**\n'
    '  - Log the rejected value.\n'
    '  - Acceptance criteria:\n'
    '    - the rejection is logged\n'
)


def decision(round_no=2, choice='continue', dispositions=None, reasoning='Fix the boundary.'):
    if dispositions is None:
        dispositions = (
            '- T1: fix — the guard belongs at the boundary.\n'
            '- T2: reject — naming is not a correctness issue.\n'
            '- T3: defer — logging is a follow-up.\n'
        )
    return (
        '**Review round:** {round}\n'
        '**Decision:** {choice}\n'
        '\n'
        '## Reasoning\n'
        '\n'
        '{reasoning}\n'
        '\n'
        '## Dispositions\n'
        '\n'
        '{dispositions}'
    ).format(round=round_no, choice=choice, reasoning=reasoning,
             dispositions=dispositions)


class ReviewAdvisorCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.tasklist = self.root / 'tasklist.md'
        self.tasklist.write_text(TASKLIST, encoding='utf-8')
        self.decision_file = self.root / 'advisor-r2.md'

    def tearDown(self):
        self._tmp.cleanup()

    def write_decision(self, text):
        self.decision_file.write_text(text, encoding='utf-8')
        return str(self.decision_file)

    def cli(self, *args, stdin=None):
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=self.root,
                              capture_output=True, text=True, input=stdin)

    def check(self, round_no=2, tasklist=None, decision_file=None):
        return self.cli('check', '--decision', decision_file or str(self.decision_file),
                        '--tasklist', tasklist or str(self.tasklist),
                        '--round', str(round_no))

    def apply(self, round_no=2, output=None):
        args = ['apply', '--decision', str(self.decision_file),
                '--tasklist', str(self.tasklist), '--round', str(round_no)]
        if output is not None:
            args += ['--output', str(output)]
        return self.cli(*args)

    def envelope(self, proc):
        self.assertTrue(proc.stdout.strip(), proc.stderr)
        return json.loads(proc.stdout)


class TestCheck(ReviewAdvisorCase):
    def test_a_valid_continue_decision(self):
        self.write_decision(decision())
        proc = self.check()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        data = self.envelope(proc)['data']
        self.assertEqual(data['decision'], 'continue')
        self.assertEqual(data['round'], 2)
        self.assertEqual(data['tasks'], 3)
        self.assertEqual(data['dispositions'], {'fix': 1, 'defer': 1, 'reject': 1})

    def test_an_escalate_decision_validates(self):
        self.write_decision(decision(choice='escalate', dispositions='- T1: defer — needs a person.\n- T2: defer — needs a person.\n- T3: defer — needs a person.\n'))
        proc = self.check()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(self.envelope(proc)['data']['decision'], 'escalate')

    def test_missing_task_disposition_is_rejected(self):
        self.write_decision(decision(dispositions='- T1: fix — guard.\n- T2: fix — rename.\n'))
        proc = self.check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn('no disposition for T3', '\n'.join(self.envelope(proc)['errors']))

    def test_unknown_task_anchor_is_rejected(self):
        self.write_decision(decision(dispositions=(
            '- T1: fix — guard.\n- T2: defer — x.\n- T3: defer — y.\n- T4: reject — z.\n')))
        proc = self.check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn('unknown task anchor T4', '\n'.join(self.envelope(proc)['errors']))

    def test_continue_with_no_fix_is_rejected(self):
        self.write_decision(decision(dispositions=(
            '- T1: defer — x.\n- T2: reject — y.\n- T3: defer — z.\n')))
        proc = self.check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn('must leave at least one task to fix',
                      '\n'.join(self.envelope(proc)['errors']))

    def test_round_mismatch_is_rejected(self):
        self.write_decision(decision(round_no=1))
        proc = self.check(round_no=2)
        self.assertEqual(proc.returncode, 1)
        self.assertIn('does not match round 2', '\n'.join(self.envelope(proc)['errors']))

    def test_an_open_task_from_another_source_is_rejected(self):
        self.write_decision(decision())
        self.tasklist.write_text(TASKLIST + '\n### checkpoint-r1\n- [ ] **Task 1: fix old**\n')
        proc = self.check()
        self.assertEqual(proc.returncode, 1)
        self.assertIn('not this review round',
                      '\n'.join(self.envelope(proc)['errors']))

    def test_empty_decision_is_exit_two(self):
        self.write_decision('')
        proc = self.check()
        self.assertEqual(proc.returncode, 2)
        self.assertIn('empty_input', proc.stderr)

    def test_stdin_tasklist(self):
        self.write_decision(decision())
        proc = self.cli('check', '--decision', str(self.decision_file), '--tasklist', '-',
                        '--round', '2', stdin=TASKLIST)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)


class TestApply(ReviewAdvisorCase):
    def test_defer_and_reject_boxes_are_checked_with_their_reason(self):
        self.write_decision(decision())
        proc = self.apply()
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        text = proc.stdout
        self.assertIn('- [ ] **Task 4 (Blocking): guard the boundary**', text)
        self.assertIn('- [x] **Task 5 (Important): rename the helper**\n'
                      '  - Disposition: reject — naming is not a correctness issue.\n', text)
        self.assertIn('- [x] **Task 6 (Important): add a debug log**\n'
                      '  - Disposition: defer — logging is a follow-up.\n', text)

    def test_apply_writes_output_file(self):
        self.write_decision(decision())
        output = self.root / 'out.md'
        proc = self.apply(output=output)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        self.assertEqual(proc.stdout, '')
        self.assertIn('- [x] **Task 5', output.read_text(encoding='utf-8'))

    def test_the_queue_parser_sees_deferred_and_rejected_as_done(self):
        self.write_decision(decision())
        self.assertEqual(self.apply(output=self.tasklist).returncode, 0)
        parser = ROOT / 'scripts' / 'tasklist_tasks.py'
        proc = subprocess.run(
            [sys.executable, str(parser), '--tasklist', str(self.tasklist),
             '--ticket-key', 'PROJ-1', '--repo', str(self.root)],
            cwd=self.root, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr + proc.stdout)
        section = json.loads(proc.stdout)['data']['sections'][0]
        statuses = [child['status'] for child in section['children']]
        self.assertEqual(statuses, ['backlog', 'done', 'done'])
        self.assertIn('Disposition: reject — naming is not a correctness issue.',
                      section['children'][1]['description'])

    def test_an_invalid_decision_does_not_write_the_output(self):
        self.write_decision(decision(dispositions='- T1: fix — only one.\n'))
        output = self.root / 'out.md'
        proc = self.apply(output=output)
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(output.exists())

    def test_escalate_is_never_applied(self):
        self.write_decision(decision(choice='escalate', dispositions=(
            '- T1: defer — needs a person.\n- T2: defer — needs a person.\n'
            '- T3: defer — needs a person.\n')))
        output = self.root / 'out.md'
        proc = self.apply(output=output)
        self.assertEqual(proc.returncode, 1)
        self.assertIn('only a continue decision can be applied', proc.stderr)
        self.assertFalse(output.exists())


class TestContractWiring(unittest.TestCase):
    def test_skill_carries_the_advisor_flag_and_checker(self):
        text = (ROOT / 'skills' / 'artel-run-reviewer' / 'SKILL.md').read_text(encoding='utf-8')
        for phrase in ('--advisor', 'review_advisor.py check', 'review_advisor.py apply',
                       'agents.advisor', 'docs/autonomous-run.md` §18',
                       'Advisor round <R>: escalate'):
            self.assertIn(phrase, text)

    def test_contract_owns_the_gate_seven_record(self):
        text = (ROOT / 'docs' / 'autonomous-run.md').read_text(encoding='utf-8')
        for phrase in ('## 18. Review advisor', 'review.advisor', '**Review round:**',
                       '**Decision:** continue', '## Dispositions', 'T1..Tn',
                       'review_advisor.py check', 'review_advisor.py apply',
                       'Advisor round <R>: escalate'):
            self.assertIn(phrase, text)

    def test_config_and_tail_name_the_opt_in(self):
        for rel in ('docs/config.md', 'skills/artel-feature-development/tail.md',
                    'skills/artel-setup/SKILL.md'):
            text = (ROOT / rel).read_text(encoding='utf-8')
            self.assertIn('review.advisor', text, rel)

    def test_advisor_agent_knows_the_gate_seven_mode(self):
        text = (ROOT / 'agents' / 'artel-advisor.md').read_text(encoding='utf-8')
        for phrase in ('docs/autonomous-run.md', 'gate-7', '**Review round:**',
                       'T1..Tn', 'continue', 'escalate'):
            self.assertIn(phrase, text)


if __name__ == '__main__':
    unittest.main()
