"""PR title rules mirrored from AdGuardSoftwareLimited/actions check-pr-metadata."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import pr_title  # noqa: E402


class TestCheck(unittest.TestCase):
    def test_a_jira_key_title_passes(self):
        self.assertEqual(pr_title.check('AW-123 Add CSV export'), [])
        self.assertEqual(pr_title.check('AW-123: Add CSV export'), [])

    def test_a_release_title_passes(self):
        self.assertEqual(pr_title.check('Release v1.2.3'), [])
        self.assertEqual(pr_title.check('Release dnr-rulesets v5.1.0-beta.0'), [])

    def test_a_title_without_a_key_is_refused(self):
        errors = pr_title.check('Add CSV export')
        self.assertEqual(len(errors), 1)
        self.assertIn('Jira', errors[0])

    def test_a_non_ascii_title_is_refused(self):
        errors = pr_title.check('AW-123 Добавить экспорт')
        self.assertEqual(len(errors), 1)
        self.assertTrue(any('non-ASCII' in error for error in errors))

    def test_a_key_with_digits_is_not_a_jira_title(self):
        self.assertTrue(pr_title.check('AW2-123 Add CSV export'))


class TestCompose(unittest.TestCase):
    def test_it_keeps_the_key_and_translates_punctuation_to_ascii(self):
        self.assertEqual(pr_title.compose('AW-1', 'Café — “quoted”'),
                         'AW-1: Cafe - "quoted"')

    def test_a_non_ascii_summary_is_dropped_and_the_slug_is_kept(self):
        title = pr_title.compose('AW-1', 'Добавить экспорт', branch='feature/AW-1-add-csv-export')
        self.assertEqual(title, 'AW-1: add csv export')

    def test_a_missing_summary_uses_the_branch_tail(self):
        self.assertEqual(pr_title.compose('AW-1', '', branch='feature/AW-1-add-csv-export'),
                         'AW-1: add csv export')

    def test_empty_everything_still_gives_a_valid_title(self):
        title = pr_title.compose('AW-1')
        self.assertEqual(title, 'AW-1: Update')
        self.assertEqual(pr_title.check(title), [])

    def test_it_stays_under_the_length_limit(self):
        title = pr_title.compose('AW-1', ' '.join(['word'] * 40))
        self.assertLessEqual(len(title), 80)
        self.assertEqual(pr_title.check(title), [])

    def test_a_key_with_digits_fails_check(self):
        self.assertTrue(pr_title.check(pr_title.compose('AW2-1', 'Export')))


class TestAscii(unittest.TestCase):
    def test_smart_punctuation_and_accents_become_ascii(self):
        self.assertEqual(pr_title.ascii_text('A\u00a0B \u2013 C\u2026 D'),
                         'A B - C... D')
        self.assertEqual(pr_title.ascii_text('na\u00efve'), 'naive')

    def test_cyrillic_is_removed_and_whitespace_collapsed(self):
        self.assertEqual(pr_title.ascii_text('  Добавить   export  '), 'export')


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(ROOT / 'scripts' / 'pr_title.py')] + list(args),
            capture_output=True, text=True)

    def test_check_prints_json_and_exits_one_on_an_invalid_title(self):
        proc = self.run_cli('check', '--title', 'добавить экспорт')
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(json.loads(proc.stdout)['ok'])

    def test_compose_prints_the_title(self):
        proc = self.run_cli('compose', '--ticket', 'AW-1', '--summary', 'Add CSV export')
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(proc.stdout.strip(), 'AW-1: Add CSV export')


if __name__ == '__main__':
    unittest.main()
