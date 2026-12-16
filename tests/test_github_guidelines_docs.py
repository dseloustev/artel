"""Doc-contract pins for the AdGuard GitHub workflow rules (2026-12-16 decision)."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def flat(rel):
    return ' '.join(read(rel).split())


class TestPrCreateRules(unittest.TestCase):
    def test_title_is_ascii_and_checked_with_the_helper(self):
        text = flat('skills/artel-pr-create/SKILL.md')
        for phrase in ('pr_title.py compose', 'pr_title.py check', 'check-pr-metadata',
                       'ASCII', 'the ASCII branch tail'):
            self.assertIn(phrase, text, phrase)

    def test_commit_rules_keep_the_key_and_ban_hash_links(self):
        text = flat('skills/artel-pr-create/SKILL.md')
        self.assertIn('<type>: <TICKET_ID> - <summary>', text)
        self.assertIn('no `#` anywhere in the message', text)

    def test_draft_ready_reviewers_and_email_preflight(self):
        text = flat('skills/artel-pr-create/SKILL.md')
        for phrase in ('gh pr ready <number>', 'vcs.commitEmailPattern', 'vcs.reviewers',
                       'requested_reviewers', 'reviewRequests'):
            self.assertIn(phrase, text, phrase)


class TestMergeRules(unittest.TestCase):
    def test_explicit_subject_and_no_hash_default(self):
        text = flat('skills/artel-bratishka-merge-approved/SKILL.md')
        self.assertIn('--subject "$title"', text)
        self.assertIn('--body ""', text)
        self.assertIn('unresolved review threads', text)

    def test_contract_doc_states_the_subject_and_thread_gate(self):
        text = flat('docs/bratishka-duty.md')
        for phrase in ('--subject "$title" --body ""', 'unresolved review threads',
                       'Branch up-to-date check'):
            self.assertIn(phrase, text, phrase)


class TestReviewProtocolDocs(unittest.TestCase):
    def test_request_fix_acknowledges_without_resolving(self):
        text = flat('skills/artel-bratishka-request-fix/SKILL.md')
        for phrase in ('ack-fix', '--thumbs-up', '--reply', 'Never resolve a thread'):
            self.assertIn(phrase, text, phrase)

    def test_address_comment_has_the_post_approval_acknowledgement(self):
        text = flat('skills/artel-address-pr-comment/SKILL.md')
        for phrase in ('After the fix (separate turn)', 'content=+1', 'replies',
                       'Never resolve the thread'):
            self.assertIn(phrase, text, phrase)

    def test_duty_doc_describes_ack_fix(self):
        text = flat('docs/bratishka-duty.md')
        for phrase in ('ack-fix', 'thumbs-up', 'never resolves a thread'):
            self.assertIn(phrase, text, phrase)


class TestTestingAndDelegateDocs(unittest.TestCase):
    def test_testing_pr_ticket_key_is_configurable(self):
        text = flat('skills/artel-bratishka-testing-pr/SKILL.md')
        self.assertIn('testingPr.ticketKey', text)
        self.assertIn('Branch up-to-date check', text)

    def test_delegate_ready_re_request_and_hygiene(self):
        text = flat('skills/artel-bratishka-delegate/SKILL.md')
        for phrase in ('gh pr ready', 'requested_reviewers', 'pr_title.py check',
                       'isDraft'):
            self.assertIn(phrase, text, phrase)

    def test_config_docs_name_the_new_keys(self):
        text = read('docs/config.md')
        for key in ('vcs.commitEmailPattern', 'vcs.reviewers',
                    'bratishka.testingPr.ticketKey'):
            self.assertIn(key, text, key)


class TestCommitAndCommentHygieneDocs(unittest.TestCase):
    def test_implementer_and_reviewer_ban_fixme(self):
        for rel in ('agents/artel-implementer.md', 'agents/artel-reviewer.md'):
            with self.subTest(rel=rel):
                text = flat(rel)
                self.assertIn('`FIXME`', text)
                self.assertIn('check-fixme', text)

    def test_task_commits_ban_hash_links(self):
        text = flat('skills/artel-feature-development/tail.md')
        self.assertIn('no `#` anywhere in the message', text)

    def test_parallel_doc_bans_hash_links_in_subjects(self):
        text = flat('docs/opencode-parallel.md')
        self.assertIn('no `#` issue reference', text)


if __name__ == '__main__':
    unittest.main()
