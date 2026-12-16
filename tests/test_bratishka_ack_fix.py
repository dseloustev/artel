"""The review-thread acknowledgement: 👍 on fixed findings, reply on invalid ones."""
import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import bratishka  # noqa: E402


def thread(index, author='bratishka-bot', resolved=False, path='a.dart', line=4,
           comment_id=None):
    comment_id = index * 100 if comment_id is None else comment_id
    return {
        'id': 'RT_' + str(index), 'path': path, 'line': line, 'body': 'fix it',
        'author': author, 'resolved': resolved, 'outdated': False, 'url': 'u',
        'comments': [{'id': 'C_' + str(index), 'database_id': comment_id,
                      'author': author, 'body': 'fix it', 'url': 'u',
                      'created_at': 't', 'body_file': ''}],
    }


class FakeGh:
    def __init__(self, threads, state='OPEN'):
        self.threads = threads
        self.state = state
        self.calls = []

    def repo_slug(self):
        return 'o/r'

    def pr(self, repo, number):
        return {'number': number, 'state': self.state}

    def review_threads(self, repo, number):
        return self.threads

    def react_review_comment(self, repo, comment_id, content='+1'):
        self.calls.append(('react', repo, comment_id, content))

    def reply_review_comment(self, repo, number, comment_id, body_file):
        self.calls.append(('reply', repo, number, comment_id, body_file))


def run(argv, gh):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = bratishka.main(argv, gh=gh, dashboard=None)
    return code, json.loads(out.getvalue())


class AckFixCase(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)
        self.dir = Path(self.repo.name)

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding='utf-8')
        return str(path)

    def gh(self, threads=None, state='OPEN'):
        return FakeGh(threads if threads is not None else [thread(1), thread(2)], state)

    def test_without_yes_it_plans_and_writes_nothing(self):
        gh = self.gh()
        code, out = run(['ack-fix', '--pr', '7', '--thumbs-up', '1',
                         '--repo', self.repo.name], gh)
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'confirmation_required')
        plan = out['error']['plan']
        self.assertEqual([item['index'] for item in plan['thumbs_up']], [1])
        self.assertEqual(plan['thumbs_up'][0]['comment_id'], 100)
        self.assertEqual(gh.calls, [])

    def test_yes_adds_thumbs_up_and_replies_without_resolving(self):
        gh = self.gh()
        reply = self.write('reply.md', 'The bot comment asked for a change the ticket excluded.')
        code, out = run(['ack-fix', '--pr', '7', '--thumbs-up', '1',
                         '--reply', '2=' + reply, '--yes', '--repo', self.repo.name], gh)
        self.assertEqual(code, 0)
        self.assertTrue(out['ok'])
        self.assertIn(('react', 'o/r', 100, '+1'), gh.calls)
        self.assertIn(('reply', 'o/r', 7, 200, reply), gh.calls)
        self.assertFalse([call for call in gh.calls if 'resolve' in str(call).lower()])
        self.assertEqual(out['data']['replies'][0]['body'],
                         'The bot comment asked for a change the ticket excluded.')

    def test_an_index_outside_the_findings_list_is_refused(self):
        code, out = run(['ack-fix', '--pr', '7', '--thumbs-up', '9',
                         '--repo', self.repo.name], self.gh())
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')

    def test_a_merged_or_closed_pr_refuses_without_writing(self):
        gh = self.gh(state='MERGED')
        code, out = run(['ack-fix', '--pr', '7', '--thumbs-up', '1', '--yes',
                         '--repo', self.repo.name], gh)
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'not_open')
        self.assertEqual(gh.calls, [])

    def test_a_missing_reply_file_writes_nothing(self):
        gh = self.gh()
        code, out = run(['ack-fix', '--pr', '7', '--thumbs-up', '1',
                         '--reply', '2=' + str(self.dir / 'gone.md'),
                         '--yes', '--repo', self.repo.name], gh)
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'missing_config')
        self.assertEqual(gh.calls, [])

    def test_all_authors_selects_human_root_threads_by_their_numbers(self):
        gh = self.gh([thread(1), thread(2, author='reviewer', path='b.dart')])
        code, out = run(['ack-fix', '--pr', '7', '--thumbs-up', '2', '--yes',
                         '--all-authors', '--repo', self.repo.name], gh)
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['thumbs_up'][0]['path'], 'b.dart')
        self.assertIn(('react', 'o/r', 200, '+1'), gh.calls)


if __name__ == '__main__':
    unittest.main()
