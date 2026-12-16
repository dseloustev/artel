"""The testing-PR selection, prompt and body."""
import copy
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import bratishka_config as cfg  # noqa: E402
import bratishka_testing as testing  # noqa: E402

CONFIG = dict(cfg.DEFAULTS)

SOURCE_100 = """**Summary**

Wrap the title.

**Notes for QA**
- Set the app language to Spanish.
- Check a larger font.

**Platforms to test**
- [x] Android
- [x] iOS
- [ ] Windows
- [x] macOS
"""

SOURCE_124 = """**Summary**

No QA sections here.
"""


class TestParsers(unittest.TestCase):
    def test_notes(self):
        self.assertEqual(testing.parse_notes(SOURCE_100),
                         '- Set the app language to Spanish.\n- Check a larger font.')

    def test_missing_notes_is_empty(self):
        self.assertEqual(testing.parse_notes(SOURCE_124), '')

    def test_platforms_are_the_checked_boxes(self):
        self.assertEqual(testing.parse_platforms(SOURCE_100), 'Android, iOS, macOS')

    def test_any_platform_is_kept_verbatim(self):
        body = '**Platforms to test**\n- [x] Any platform\n'
        self.assertEqual(testing.parse_platforms(body), 'Any platform')

    def test_missing_platforms(self):
        self.assertEqual(testing.parse_platforms(SOURCE_124),
                         'Not specified in the source PR')

    def test_ticket(self):
        self.assertEqual(testing.ticket_of('AW-3320: wrap the title'), 'AW-3320')
        self.assertEqual(testing.ticket_of('no key'), '—')


class TestBody(unittest.TestCase):
    def task(self, number, title, head, body):
        return {'number': number, 'title': title, 'head': head, 'body': body,
                'url': 'https://github.com/o/r/pull/{}'.format(number)}

    def test_body_has_the_eight_parts(self):
        tasks = [self.task(100, 'AW-3320: wrap the backup title', 'agent/x', SOURCE_100)]
        body = testing.build_body(
            tasks, CONFIG, date(2026, 11, 3), 'master', 'c284403',
            {100: [{'name': 'build', 'bucket': 'pass'}]},
            ['All merges were clean.'], ['flutter analyze — clean'])
        for heading in ('## Summary', '## Tasks', '## Notes for QA',
                        '## CI status of source PRs', '## Merge notes',
                        '## Local verification'):
            self.assertIn(heading, body)
        self.assertIn('- **AW-3320** — [#100 AW-3320: wrap the backup title]'
                      '(https://github.com/o/r/pull/100)', body)
        self.assertIn('### AW-3320 — PR #100', body)
        self.assertIn('**Platforms to test:** Android, iOS, macOS', body)
        self.assertIn('Single testing PR for 2026-11-03', body)

    def test_missing_notes_are_named(self):
        tasks = [self.task(124, 'AW-3321: fix the fee label', 'agent/y', SOURCE_124)]
        body = testing.build_body(tasks, CONFIG, date(2026, 11, 3), 'master', 'abc',
                                  {}, [], [])
        self.assertIn('does not declare QA notes or platforms', body)


class TestPrompt(unittest.TestCase):
    def test_prompt_lists_the_branches_and_the_marker(self):
        tasks = [{'number': 100, 'title': 'AW-3320: x', 'head': 'agent/x',
                  'body': SOURCE_100, 'url': 'u'}]
        prompt = testing.build_prompt(tasks, CONFIG, date(2026, 11, 3), 'master',
                                      'artel-123')
        self.assertIn('PR #100, head branch agent/x', prompt)
        self.assertIn('feature/testing-03-11-26', prompt)
        self.assertIn('Testing 03-11-26', prompt)
        self.assertIn('Do not merge the testing PR', prompt)
        self.assertIn('Run id: artel-123', prompt)
        self.assertIn('--assignee @me', prompt)

    def test_plan_names_the_resolved_repository_in_the_prompt(self):
        class FakeGh:
            def repo_slug(self):
                return 'o/r'

            def open_prs(self, repo, author=None):
                return [{'number': 100, 'title': 'AW-3320: x', 'url': 'u',
                         'head': 'agent/x', 'author': 'bratishka-bot',
                         'draft': False, 'state': 'OPEN',
                         'created_at': '2026-11-03T10:00:00Z',
                         'body': SOURCE_100, 'review_decision': '',
                         'mergeable': 'MERGEABLE', 'merge_state': 'CLEAN'}]

            def reviews(self, repo, number):
                return [{'login': 'dev', 'state': 'APPROVED',
                         'submitted_at': 't', 'body': ''}]

            def team_members(self, org, team):
                return {'dev'}

            def default_branch(self, repo):
                return 'master'

            def base_sha(self, repo, ref):
                return 'abc'

        plan = testing.plan({'repo': '', 'teams': {'codeReview': 'devs', 'qa': ''}},
                            FakeGh(), day=date(2026, 11, 3))
        self.assertIn('Repository: `o/r`', plan['prompt'])
        self.assertNotIn("this checkout's origin", plan['prompt'])


class TestOverrides(unittest.TestCase):
    """A host file replaces the built-in prompt or body; the vocabulary is closed."""

    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)
        self.dir = Path(self.repo.name)

    def config(self, **sections):
        block = copy.deepcopy(cfg.DEFAULTS)
        for name, values in sections.items():
            block[name].update(values)
        return block

    def write(self, name, text):
        path = self.dir / name
        path.write_text(text, encoding='utf-8')
        return str(path)

    def test_render_substitutes_and_keeps_doubled_braces_literal(self):
        self.assertEqual(testing.render_override('a {date} {{lit}}', {'date': 'X'}),
                         'a X {lit}')

    def test_an_unknown_placeholder_is_refused(self):
        with self.assertRaises(cfg.ConfigError) as ctx:
            testing.render_override('a {typo}', {'date': 'X'})
        self.assertEqual(ctx.exception.kind, 'invalid_config')
        self.assertIn('{typo}', ctx.exception.message)

    def test_the_prompt_override_is_used_verbatim(self):
        path = self.write('prompt.md', '{repo_line}\n\n{tasks}\n\nRun id: {run_id}\n')
        config = self.config(spawn={'promptFile': path})
        text = testing.build_prompt([], config, date(2026, 11, 3), 'master', 'artel-1')
        self.assertEqual(text, "Repository: this checkout's origin\n\n"
                               '- No source PRs are selected.\n\nRun id: artel-1\n')

    def test_a_prompt_override_without_the_run_id_is_refused(self):
        path = self.write('prompt.md', 'no marker here\n')
        config = self.config(spawn={'promptFile': path})
        with self.assertRaises(cfg.ConfigError) as ctx:
            testing.build_prompt([], config, date(2026, 11, 3), 'master', 'artel-1')
        self.assertIn('Run id:', ctx.exception.message)

    def test_the_body_override_is_used_verbatim(self):
        path = self.write('body.md', '## Summary\n\n{count} source PRs on {date}\n\n{one_day}\n')
        config = self.config(testingPr={'bodyFile': path})
        text = testing.build_body([], config, date(2026, 11, 3), 'master', 'abc1234',
                                  {}, [], [])
        self.assertIn('0 source PRs on 2026-11-03', text)
        self.assertIn('lives one day', text)

    def test_a_missing_override_file_is_a_config_error(self):
        config = self.config(testingPr={'bodyFile': str(self.dir / 'gone.md')})
        with self.assertRaises(cfg.ConfigError) as ctx:
            testing.build_body([], config, date(2026, 11, 3), 'master', 'abc', {}, [], [])
        self.assertEqual(ctx.exception.kind, 'missing_config')

    def test_no_override_keeps_the_built_in_shape(self):
        text = testing.build_prompt([], CONFIG, date(2026, 11, 3), 'master', 'artel-1')
        self.assertIn('# Daily testing PR — 2026-11-03', text)

    def test_the_no_git_fallback_prompt_is_mechanical_only(self):
        tasks = [{'number': 100, 'title': 'AW-3320: x', 'head': 'agent/x',
                  'head_sha': 'deadbee', 'body': SOURCE_100, 'url': 'u'}]
        block = testing.build_fallback(tasks, dict(cfg.DEFAULTS, repo='o/r'),
                                       date(2026, 11, 3), 'master', 'abc1234',
                                       repo='o/r', title='Testing 03-11-26',
                                       branch='feature/testing-03-11-26')
        prompt = block['prompt']
        self.assertEqual(block['idempotency_key'], 'testing-pr:2026-11-03')
        self.assertIn('`agent/x` at `deadbee` (PR #100)', prompt)
        self.assertIn('`feature/testing-03-11-26`', prompt)
        self.assertIn('`git merge --no-ff`', prompt)
        for constraint in ('Do not create a pull request',
                           'Do not push to the base branch or to any source branch',
                           'Do not resolve a conflict',
                           'Do not create any commit other than the merge commits',
                           'Do not rebase, squash or force-push',
                           'On branch protection, stop and report it'):
            self.assertIn(constraint, prompt)
        self.assertEqual(block['task_kind'], 'agent')
        self.assertNotIn('head_ref', block)

    def test_the_shipped_assets_use_only_the_vocabulary(self):
        assets = (('skills/artel-bratishka-testing-pr/assets/coder-prompt.md',
                   testing.PROMPT_PLACEHOLDERS),
                  ('skills/artel-bratishka-testing-pr/assets/testing-pr-body.md',
                   testing.BODY_PLACEHOLDERS))
        for rel, vocabulary in assets:
            with self.subTest(rel):
                text = (ROOT / rel).read_text(encoding='utf-8')
                found = set(testing.PLACEHOLDER_RE.findall(text))
                self.assertEqual(set(), found - set(vocabulary),
                                 '{} uses a placeholder the engine never fills'.format(rel))


def pr_record(number, title='AW-1: a change', head='agent/x', draft=False):
    return {'number': number, 'title': title, 'url': 'https://github.com/o/r/pull/{}'.format(number),
            'head': head, 'head_sha': 'sha{}'.format(number), 'base_ref': 'master',
            'author': 'bratishka-bot', 'draft': draft, 'state': 'OPEN',
            'created_at': '2026-11-03T10:00:00Z', 'body': SOURCE_100,
            'review_decision': '', 'mergeable': 'MERGEABLE', 'merge_state': 'CLEAN'}


DEV = {'login': 'dev', 'state': 'APPROVED', 'submitted_at': '2026-11-03T10:00:00Z',
       'body': ''}
QA = {'login': 'qa1', 'state': 'APPROVED', 'submitted_at': '2026-11-03T11:00:00Z',
      'body': ''}


class PlanGh:
    def __init__(self, prs, reviews=None, teams=None):
        self.prs = prs
        self.review_map = reviews or {}
        self.teams = teams if teams is not None else {'devs': {'dev'}, 'qa': {'qa1'}}

    def repo_slug(self):
        return 'o/r'

    def open_prs(self, repo, author=None):
        return self.prs

    def reviews(self, repo, number):
        return self.review_map.get(number, [])

    def team_members(self, org, team):
        if self.teams.get(team) is None and team in self.teams:
            from bratishka_gh import GhError
            raise GhError('forbidden', 'read:org missing')
        return self.teams.get(team)

    def default_branch(self, repo):
        return 'master'

    def base_sha(self, repo, ref):
        return 'abc'

    def checks(self, repo, number):
        return []

    def call(self, args):
        return 'remote-sha\n'

    def create_pr(self, repo, base_ref, branch, title, body_file, assignee='@me'):
        self.created = (repo, base_ref, branch, title, assignee)
        return 'https://github.com/o/r/pull/99'


PLAN_CONFIG = {'repo': 'o/r', 'teams': {'codeReview': 'devs', 'qa': 'qa'},
               'botLogin': 'bratishka-bot', 'excludeTitlePatterns': ['chore:']}


class TestPlanExclusions(unittest.TestCase):
    """Every dropped PR is reported with the reason that dropped it."""

    def plan(self, gh, config=None):
        return testing.plan(dict(PLAN_CONFIG, **(config or {})), gh,
                            day=date(2026, 11, 3))

    def test_each_drop_carries_its_own_reason(self):
        prs = [
            pr_record(1),                                   # selected
            pr_record(2),                                   # no approval
            pr_record(3),                                   # QA already approved
            pr_record(4, draft=True),                       # draft
            pr_record(5, title='Testing 03-11-26',
                      head='feature/testing-03-11-26'),     # testing PR
            pr_record(6, title='chore: bump deps'),         # excluded title
        ]
        reviews = {1: [DEV], 2: [], 3: [DEV, QA], 4: [DEV], 5: [DEV], 6: [DEV]}
        data = self.plan(PlanGh(prs, reviews))
        self.assertEqual([task['number'] for task in data['tasks']], [1])
        reasons = {item['number']: item['reason'] for item in data['excluded']}
        self.assertEqual(reasons[2], 'no human code approval')
        self.assertEqual(reasons[3], 'QA already approved')
        self.assertEqual(reasons[4], 'draft')
        self.assertEqual(reasons[5], 'testing PR')
        self.assertEqual(reasons[6], 'title matched excludeTitlePatterns')

    def test_a_selected_pr_carries_its_notes_and_platforms(self):
        task = self.plan(PlanGh([pr_record(1)], {1: [DEV]}))['tasks'][0]
        self.assertIn('Set the app language to Spanish.', task['notes'])
        self.assertEqual(task['platforms'], 'Android, iOS, macOS')

    def test_a_configured_ticket_key_prefixes_title_and_branch(self):
        config = dict(PLAN_CONFIG)
        config['testingPr'] = dict(cfg.DEFAULTS['testingPr'], ticketKey='AW-1')
        data = testing.plan(config, PlanGh([pr_record(1)], {1: [DEV]}),
                            day=date(2026, 11, 3))
        self.assertEqual(data['title'], 'AW-1 Testing 03-11-26')
        self.assertEqual(data['branch'], 'feature/AW-1-testing-03-11-26')
        self.assertIn('AW-1 Testing 03-11-26', data['prompt'])
        self.assertIn('feature/AW-1-testing-03-11-26', data['prompt'])

    def test_a_dropped_pr_carries_its_url_and_title(self):
        data = self.plan(PlanGh([pr_record(2)], {2: []}))
        self.assertEqual(data['excluded'][0]['number'], 2)
        self.assertEqual(data['excluded'][0]['url'], 'https://github.com/o/r/pull/2')

    def test_an_unreadable_code_review_team_is_named(self):
        gh = PlanGh([pr_record(1)], {1: [DEV]}, teams={'devs': None, 'qa': {'qa1'}})
        data = self.plan(gh)
        reasons = {item['number']: item['reason'] for item in data['excluded']}
        self.assertIn('review state unreadable', reasons[1])

    def test_an_unreadable_qa_team_is_flagged_and_the_pr_stays_a_candidate(self):
        gh = PlanGh([pr_record(1)], {1: [DEV]}, teams={'devs': {'dev'}, 'qa': None})
        data = self.plan(gh)
        self.assertTrue(data['qa_team_unreadable'])
        self.assertEqual([task['number'] for task in data['tasks']], [1])
        self.assertTrue(data['tasks'][0]['qa_unknown'])

    def test_a_readable_qa_team_is_not_flagged(self):
        data = self.plan(PlanGh([pr_record(1)], {1: [DEV]}))
        self.assertFalse(data['qa_team_unreadable'])

    def test_the_qa_login_fallback_silences_the_flag(self):
        gh = PlanGh([pr_record(1)], {1: [DEV]}, teams={'devs': {'dev'}, 'qa': None})
        data = self.plan(gh, {'qaLogins': ['qa1']})
        self.assertFalse(data['qa_team_unreadable'])


class TestOpenFromBranch(unittest.TestCase):
    """`testing-pr-open` opens the PR only for the verified remote head."""

    def run_open(self, gh, argv):
        import contextlib
        import io
        import json
        import bratishka
        with tempfile.TemporaryDirectory() as repo:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = bratishka.main(argv + ['--repo', repo], gh=gh)
        return code, json.loads(out.getvalue())

    def test_a_head_that_differs_from_the_reported_one_opens_nothing(self):
        gh = PlanGh([pr_record(1)], {1: [DEV]})
        code, out = self.run_open(gh, ['testing-pr-open', '--include', '1',
                                       '--head-sha', 'reported-sha'])
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'head_mismatch')
        self.assertEqual(out['error']['remote_head'], 'remote-sha')
        self.assertFalse(getattr(gh, 'created', None))

    def test_the_verified_head_opens_the_planned_pr(self):
        gh = PlanGh([pr_record(1)], {1: [DEV]})
        code, out = self.run_open(gh, ['testing-pr-open', '--include', '1',
                                       '--head-sha', 'remote-sha'])
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['pr_url'], 'https://github.com/o/r/pull/99')
        self.assertEqual(gh.created[2], out['data']['branch'])
        self.assertEqual(gh.created[4], '@me')


class TestNoGitEnvelope(unittest.TestCase):
    """`no_git` carries the mechanical delegate task, never a silent dead end."""

    def test_the_envelope_names_the_fallback_task(self):
        import contextlib
        import io
        import bratishka
        tasks = [{'number': 100, 'title': 'AW-3320: x', 'head': 'agent/x',
                  'head_sha': 'deadbee', 'body': SOURCE_100, 'url': 'u'}]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = bratishka._no_git({'repo': '.'}, {'repo': 'o/r'}, tasks,
                                     date(2026, 11, 3), 'master', 'abc1234', 'o/r',
                                     'Testing 03-11-26', 'feature/testing-03-11-26',
                                     'bratishka-testing-pr-local', lambda: 0)
        self.assertEqual(code, 2)
        import json
        envelope = json.loads(out.getvalue())
        self.assertEqual(envelope['error']['kind'], 'no_git')
        self.assertEqual(envelope['error']['delegate']['idempotency_key'],
                         'testing-pr:2026-11-03')
        self.assertIn('Do not create a pull request', envelope['error']['delegate']['prompt'])
