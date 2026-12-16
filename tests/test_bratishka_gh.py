"""The gh layer: commands, JSON shapes, and the write surface."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import bratishka_gh as ghmod  # noqa: E402


class Fake:
    def __init__(self, answers):
        self.answers = answers
        self.calls = []

    def __call__(self, args):
        self.calls.append(list(args))
        for needle, answer in self.answers:
            if any(needle in arg for arg in args):
                return answer
        raise AssertionError('unexpected gh call: {}'.format(args))


def client(answers):
    fake = Fake(answers)
    return ghmod.Gh(call=fake), fake


def review_threads_page(nodes, has_next=False, cursor=None):
    """One GraphQL answer for `reviewThreads`, page info included."""
    return {'data': {'repository': {'pullRequest': {'reviewThreads': {
        'pageInfo': {'hasNextPage': has_next, 'endCursor': cursor},
        'nodes': nodes}}}}}


def review_thread(**overrides):
    """A raw `reviewThreads` node: one bot root comment and one human reply."""
    node = {
        'id': 'RT_1', 'isResolved': False, 'isOutdated': True,
        'path': 'a.dart', 'line': None, 'startLine': None, 'originalLine': 4,
        'diffSide': 'RIGHT',
        'comments': {'nodes': [
            {'id': 'C_1', 'databaseId': 101, 'author': {'login': 'bratishka-bot'},
             'body': 'fix this', 'createdAt': 't1', 'url': 'u1',
             'diffHunk': '@@ -2,3 +2,3 @@\n a\n-b\n+c'},
            {'id': 'C_2', 'databaseId': 102, 'author': {'login': 'reviewer'},
             'body': 'not like that', 'createdAt': 't2', 'url': 'u2',
             'diffHunk': '@@ -2,3 +2,3 @@\n a\n-b\n+c'},
        ]},
    }
    node.update(overrides)
    return node


class TestReads(unittest.TestCase):
    def test_repo_slug(self):
        gh, fake = client([('view', 'o/r')])
        self.assertEqual(gh.repo_slug(), 'o/r')
        self.assertIn('nameWithOwner', fake.calls[0])

    def test_open_prs_normalizes(self):
        raw = [{'number': 7, 'title': 'AW-1 x', 'url': 'u', 'headRefName': 'agent/x',
                'headRefOid': 'abc123', 'baseRefName': 'master',
                'author': {'login': 'bratishka-bot'}, 'isDraft': False, 'state': 'OPEN',
                'createdAt': '2026-11-03T11:55:49Z', 'body': 'b',
                'reviewDecision': 'APPROVED', 'mergeable': 'MERGEABLE',
                'mergeStateStatus': 'CLEAN'}]
        gh, fake = client([('list', json.dumps(raw))])
        prs = gh.open_prs('o/r', 'bratishka-bot')
        self.assertEqual(prs[0]['number'], 7)
        self.assertEqual(prs[0]['head'], 'agent/x')
        self.assertEqual(prs[0]['head_sha'], 'abc123')
        self.assertEqual(prs[0]['base_ref'], 'master')
        self.assertEqual(prs[0]['author'], 'bratishka-bot')
        self.assertEqual(prs[0]['merge_state'], 'CLEAN')
        self.assertIn('--author', fake.calls[0])
        self.assertIn('headRefOid', fake.calls[0][fake.calls[0].index('--json') + 1])

    def test_a_pr_payload_without_the_sha_and_base_normalizes_to_empty(self):
        raw = [{'number': 7, 'headRefName': 'agent/x'}]
        gh, _ = client([('list', json.dumps(raw))])
        prs = gh.open_prs('o/r')
        self.assertEqual(prs[0]['head_sha'], '')
        self.assertEqual(prs[0]['base_ref'], '')

    def test_reviews_normalizes(self):
        raw = [{'user': {'login': 'qa'}, 'state': 'APPROVED',
                'submitted_at': '2026-11-05T05:00:00Z', 'body': ''}]
        gh, _ = client([('reviews', json.dumps(raw))])
        self.assertEqual(gh.reviews('o/r', 7)[0]['login'], 'qa')

    def test_checks_normalizes(self):
        raw = [{'name': 'build', 'state': 'SUCCESS', 'bucket': 'pass', 'link': 'l'}]
        gh, _ = client([('checks', json.dumps(raw))])
        self.assertEqual(gh.checks('o/r', 7)[0]['bucket'], 'pass')

    def test_review_threads_flattens_graphql(self):
        raw = review_threads_page([review_thread()])
        gh, _ = client([('graphql', json.dumps(raw))])
        threads = gh.review_threads('o/r', 7)
        self.assertEqual(threads[0]['path'], 'a.dart')
        self.assertEqual(threads[0]['body'], 'fix this')

    def test_review_threads_carry_the_code_anchor(self):
        raw = review_threads_page([review_thread()])
        gh, _ = client([('graphql', json.dumps(raw))])
        thread = gh.review_threads('o/r', 7)[0]
        self.assertEqual(thread['id'], 'RT_1')
        self.assertTrue(thread['outdated'])
        self.assertFalse(thread['resolved'])
        self.assertIsNone(thread['line'])
        self.assertEqual(thread['original_line'], 4)
        self.assertEqual(thread['side'], 'RIGHT')
        self.assertIn('+c', thread['hunk'])
        self.assertEqual(thread['url'], 'u1')
        self.assertEqual([c['author'] for c in thread['comments']],
                         ['bratishka-bot', 'reviewer'])
        self.assertEqual(thread['comments'][1]['body'], 'not like that')
        self.assertEqual(thread['comments'][0]['id'], 'C_1')
        self.assertEqual(thread['comments'][0]['database_id'], 101)

    def test_review_threads_ask_for_the_anchor_context(self):
        gh, fake = client([('graphql', json.dumps(review_threads_page([])))])
        gh.review_threads('o/r', 7)
        sent = ' '.join(fake.calls[0])
        for field in ('isOutdated', 'originalLine', 'diffHunk', 'pageInfo',
                      'endCursor', 'url', 'databaseId'):
            self.assertIn(field, sent, field)
        self.assertNotIn('after=', sent)

    def test_review_threads_follow_page_info(self):
        pages = [review_threads_page([review_thread(path='a.dart')], True, 'c1'),
                 review_threads_page([review_thread(path='b.dart')], False, None)]
        calls = []

        def call(args):
            calls.append(list(args))
            return json.dumps(pages[len(calls) - 1])

        threads = ghmod.Gh(call=call).review_threads('o/r', 7)
        self.assertEqual([t['path'] for t in threads], ['a.dart', 'b.dart'])
        self.assertIn('after=c1', ' '.join(calls[1]))

    def test_review_threads_stop_at_the_page_ceiling(self):
        calls = []

        def call(args):
            calls.append(list(args))
            return json.dumps(review_threads_page([], True, 'c'))

        ghmod.Gh(call=call).review_threads('o/r', 7)
        self.assertEqual(len(calls), ghmod.THREAD_PAGES)

    def test_team_members_returns_a_set(self):
        gh, _ = client([('members', 'qa1\nqa2\n')])
        self.assertEqual(gh.team_members('org', 'qa-team'), {'qa1', 'qa2'})

    def test_a_missing_team_is_not_found(self):
        def boom(args):
            raise ghmod.GhError('not_found', 'HTTP 404')
        gh = ghmod.Gh(call=boom)
        with self.assertRaises(ghmod.GhError) as ctx:
            gh.team_members('org', 'nope')
        self.assertEqual(ctx.exception.kind, 'not_found')

    def test_base_sha(self):
        gh, _ = client([('commits', 'abc123')])
        self.assertEqual(gh.base_sha('o/r', 'master'), 'abc123')


class TestWrites(unittest.TestCase):
    def test_comment(self):
        gh, fake = client([('comment', '')])
        gh.comment_pr('o/r', 7, '/tmp/body.md')
        self.assertEqual(fake.calls[0][:4], ['pr', 'comment', '7', '--repo'])

    def test_close(self):
        gh, fake = client([('close', '')])
        gh.close_pr('o/r', 7, 'done', delete_branch=True)
        self.assertIn('--delete-branch', fake.calls[0])
        self.assertIn('--comment', fake.calls[0])

    def test_merge_is_squash(self):
        gh, fake = client([('merge', '')])
        gh.merge_pr('o/r', 7)
        self.assertIn('--squash', fake.calls[0])
        self.assertNotIn('--delete-branch', fake.calls[0])

    def test_merge_sets_the_subject_and_body(self):
        gh, fake = client([('merge', '')])
        gh.merge_pr('o/r', 7, subject='AW-1 Add CSV export', body='')
        self.assertIn('--subject', fake.calls[0])
        self.assertEqual(fake.calls[0][fake.calls[0].index('--subject') + 1],
                         'AW-1 Add CSV export')
        self.assertIn('--body', fake.calls[0])
        self.assertEqual(fake.calls[0][fake.calls[0].index('--body') + 1], '')

    def test_ready_pr(self):
        gh, fake = client([('ready', '')])
        gh.ready_pr('o/r', 7)
        self.assertEqual(fake.calls[0][:3], ['pr', 'ready', '7'])
        self.assertIn('--repo', fake.calls[0])

    def test_request_reviewers(self):
        gh, fake = client([('api', '')])
        gh.request_reviewers('o/r', 7, reviewers=['octocat'], teams=['devs'])
        call = fake.calls[0]
        self.assertIn('POST', call)
        self.assertTrue(any('requested_reviewers' in arg for arg in call))
        self.assertIn('reviewers[]=octocat', call)
        self.assertIn('team_reviewers[]=devs', call)

    def test_react_review_comment(self):
        gh, fake = client([('api', '')])
        gh.react_review_comment('o/r', 101)
        call = fake.calls[0]
        self.assertIn('POST', call)
        self.assertTrue(any('/pulls/comments/101/reactions' in arg for arg in call))
        self.assertIn('content=+1', call)

    def test_reply_review_comment(self):
        gh, fake = client([('api', '')])
        gh.reply_review_comment('o/r', 7, 101, '/tmp/reply.md')
        call = fake.calls[0]
        self.assertIn('POST', call)
        self.assertTrue(any('/pulls/7/comments/101/replies' in arg for arg in call))
        self.assertIn('body=@/tmp/reply.md', call)

    def test_update_branch(self):
        gh, fake = client([('api', '')])
        gh.update_branch('o/r', 7)
        self.assertIn('api', fake.calls[0])
        self.assertIn('PUT', fake.calls[0])
        self.assertTrue(any('update-branch' in a for a in fake.calls[0]))

    def test_create_pr(self):
        gh, fake = client([('create', 'https://github.com/o/r/pull/9')])
        url = gh.create_pr('o/r', 'master', 'feature/testing-01-11-26',
                           'Testing 01-11-26', '/tmp/body.md', assignee='me')
        self.assertIn('--assignee', fake.calls[0])
        self.assertEqual(url, 'https://github.com/o/r/pull/9')

    def test_create_pr_can_open_a_draft(self):
        gh, fake = client([('create', 'https://github.com/o/r/pull/9')])
        gh.create_pr('o/r', 'master', 'feature/AW-1-x', 'AW-1 x', draft=True)
        self.assertIn('--draft', fake.calls[0])
