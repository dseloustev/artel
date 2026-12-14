"""The upstream alignment trace says what was adopted, from where, and why not.

Not a behaviour test: the sources live in `AdGuardSoftwareLimited/ai-plugins`, a private
repository this checkout cannot read at test time, so the trace is the only durable record.
The test pins what a later edit could silently lose — the two adopted conventions, the row
that marks the hand-back as artel's own, and the fact that artel's rollback names still cover
the list `jira-status-workflow.md` publishes.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import bratishka_delegate  # noqa: E402


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def flat(rel):
    return ' '.join(read(rel).split())


class TestTheTrace(unittest.TestCase):
    def test_the_hand_back_is_recorded_as_artels_own(self):
        text = read('docs/changelog.md')
        row = next(line for line in text.splitlines()
                   if line.startswith('| `artel-bratishka-return-to-human`'))
        self.assertIn('no upstream skill', row)
        self.assertIn('jira-status-workflow.md', row)
        self.assertIn('bratishka.return.commentLanguage', row)

    def test_the_trace_records_the_upstream_check(self):
        text = flat('docs/changelog.md')
        self.assertIn('Re-checked on 2026-12-14', text)
        self.assertIn("`[Unreleased]` section is empty", text)

    def test_the_wth_adoptions_are_named_with_their_sources(self):
        text = flat('docs/changelog.md')
        for phrase in ('plugins/wth', 'merge-conflict-resolver', 'description-editor.md',
                       'Not adopted, and why'):
            self.assertIn(phrase, text, phrase)
        for refused in ('creating-jira-issue', 'team-review', 'review-resolver'):
            self.assertIn(refused, text, refused)


class TestMergeConflictsRules(unittest.TestCase):
    """The dependency-version rule `merge-conflict-resolver` publishes, in artel's voice."""

    def test_the_skill_decides_versions_by_rule(self):
        text = flat('skills/artel-merge-conflicts/SKILL.md')
        for phrase in ('the newer version wins, never a side wholesale',
                       'Dependency versions are not a judgement call',
                       '`1.10` is newer than `1.9`', 'incoming downgrade',
                       'never newer-wins on those hunks',
                       'merged cleanly are never inspected'):
            self.assertIn(phrase, text, phrase)

    def test_the_critical_rules_forbid_taking_a_side_for_a_version(self):
        text = flat('skills/artel-merge-conflicts/SKILL.md')
        self.assertIn("Never resolve a dependency version by taking a side wholesale", text)

    def test_the_reference_entry_carries_the_rule(self):
        text = flat('docs/skills-reference.md')
        section = text.split('### merge-conflicts', 1)[1].split('### ', 1)[0]
        self.assertIn('the newer literal wins', section)
        self.assertIn('incoming downgrade asks', section)


class TestPrDescriptionSecondReader(unittest.TestCase):
    def test_the_skill_reads_the_draft_back(self):
        text = flat('skills/artel-pr-description/SKILL.md')
        for phrase in ('## Second reader: the description against the diff', 'The diff wins',
                       'Fix the writing, not the change', 'One send-back',
                       'never loop a third time'):
            self.assertIn(phrase, text, phrase)

    def test_the_second_reader_never_moves_the_sections_or_the_title(self):
        text = flat('skills/artel-pr-description/SKILL.md')
        self.assertIn('no section added, renamed or reordered', text)
        self.assertIn('`pr-create` composes it, and nothing in this check writes it', text)

    def test_the_reference_entry_carries_the_pass(self):
        text = flat('docs/skills-reference.md')
        section = text.split('### pr-description', 1)[1].split('### ', 1)[0]
        self.assertIn('read back against the diff as a second reader', section)


class TestTrackerStatusMatchesUpstream(unittest.TestCase):
    """`jira-status-workflow.md`'s rollback names, which artel adopts as they stand."""

    NAMES = ('Back to To Do', 'Reopen', 'Return to backlog', 'Вернуть в работу')

    def move(self, name):
        transitions = [{'id': '1', 'name': name, 'to': {'name': 'To Do'}}]
        return bratishka_delegate.resolve_status(transitions, 'return',
                                                 current='Code Review')

    def test_every_published_rollback_name_comes_back_as_confirm(self):
        for name in self.NAMES:
            with self.subTest(name=name):
                self.assertEqual(self.move(name)['outcome'], 'confirm', name)

    def test_the_russian_rollback_words_are_carried(self):
        for word in ('вернуть', 'назад'):
            with self.subTest(word=word):
                self.assertIn(word, bratishka_delegate.ROLLBACK_WORDS)


if __name__ == '__main__':
    unittest.main()
