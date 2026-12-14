"""The hand-back: `return-pr`, its plan, its comments and its guards.

Two halves. The pure half is `scripts/bratishka_return.py` and is tested without
a client; the CLI half runs `bratishka.main` against a fake `gh`, so the close,
the journal and the refusals are pinned where the skill meets them.

Contract: docs/bratishka-duty.md (`## Returning a task to a human`).
"""
import contextlib
import copy
import io
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import bratishka  # noqa: E402
import bratishka_config  # noqa: E402
import bratishka_return  # noqa: E402


def config(**overrides):
    block = copy.deepcopy(bratishka_config.DEFAULTS)
    block['return']['removeLabels'] = ['bratishka-wallet']
    block.update(overrides)
    return block


def pull_request(number=7, title='AW-12 fix the snackbar', state='OPEN',
                 author='bratishka-bot', head='agent/aw-12'):
    return {'number': number, 'title': title, 'url': 'https://gh/o/r/pull/{}'.format(number),
            'head': head, 'author': author, 'state': state}


def issue(labels=('bratishka-wallet',), status='Code Review', category='indeterminate',
          key='AW-12'):
    return {'key': key, 'url': 'https://tracker/{}'.format(key),
            'fields': {'labels': list(labels),
                       'status': {'name': status,
                                  'statusCategory': {'key': category}}}}


def transitions(to='To Do', name='Back to To Do'):
    return [{'id': '11', 'name': name, 'to': {'name': to}}]


REASON = 'The requirements need clarifying and the screen has to be seen.'


class TestPlan(unittest.TestCase):
    def plan(self, **overrides):
        values = {'pr': pull_request(), 'key': 'AW-12', 'issue': issue(),
                  'transitions': transitions(), 'config': config(), 'reason': REASON}
        values.update(overrides)
        return bratishka_return.plan(**values)

    def test_a_ready_hand_back_carries_both_comments_and_the_move(self):
        plan = self.plan()
        self.assertEqual(plan['outcome'], 'ready')
        self.assertEqual(plan['status'], {'from': 'Code Review', 'to': 'To Do'})
        self.assertEqual(plan['labels']['add'], ['human-only'])
        self.assertEqual(plan['labels']['remove'], ['bratishka-wallet'])
        self.assertIn('A human should do this task, not the bot, because:',
                      plan['comments']['pr'])
        self.assertIn(REASON, plan['comments']['pr'])
        self.assertIn(bratishka_return.MARKER, plan['comments']['pr'])
        self.assertIn('agent/aw-12', plan['comments']['pr'])
        self.assertIn('https://tracker/AW-12', plan['comments']['pr'])
        self.assertIn(REASON, plan['comments']['ticket'])
        self.assertNotIn(bratishka_return.MARKER, plan['comments']['ticket'])

    def test_the_close_comment_is_its_own_idempotency_marker(self):
        plan = self.plan()
        comments = [{'body': 'looks fine to me'},
                    {'body': plan['comments']['pr']}]
        self.assertTrue(bratishka_return.carries_marker(comments))
        self.assertFalse(bratishka_return.carries_marker([{'body': 'looks fine'}]))

    def test_an_already_closed_hand_back_only_needs_the_ticket_writes(self):
        plan = self.plan(
            pr=pull_request(state='CLOSED'),
            comments=[{'body': 'Handed back to a human.\n\n' + bratishka_return.MARKER}])
        self.assertEqual(plan['outcome'], 'closed-by-handback')
        self.assertEqual(plan['labels']['add'], ['human-only'])
        self.assertEqual(plan['status']['to'], 'To Do')

    def test_a_closed_pull_request_without_the_marker_is_refused(self):
        plan = self.plan(pr=pull_request(state='MERGED'),
                         comments=[{'body': 'shipped'}])
        self.assertEqual(plan['outcome'], 'not-open')
        self.assertIn('MERGED', plan['reason'])

    def test_a_human_authored_pull_request_is_refused(self):
        plan = self.plan(pr=pull_request(author='someone'))
        self.assertEqual(plan['outcome'], 'wrong-author')
        self.assertIn('bratishka-bot', plan['reason'])

    def test_a_testing_pull_request_goes_to_the_cancel_skill(self):
        plan = self.plan(pr=pull_request(title='Testing 01-12-26',
                                         head='feature/testing-01-12-26'))
        self.assertEqual(plan['outcome'], 'testing-pr')
        self.assertIn('/artel-bratishka-cancel-testing-pr', plan['reason'])

    def test_a_live_bot_task_stops_the_hand_back(self):
        plan = self.plan(active_tasks=[{'id': 't-9', 'status': 'active'}])
        self.assertEqual(plan['outcome'], 'bot-working')
        self.assertIn('t-9', plan['reason'])
        self.assertEqual([task['id'] for task in plan['active_tasks']], ['t-9'])

    def test_an_unreadable_dashboard_is_a_warning_not_a_pass(self):
        self.assertIn('task-state-unknown', self.plan()['warnings'])
        self.assertEqual(self.plan(active_tasks=[])['warnings'], [])

    def test_a_move_the_aliases_cannot_resolve_stops_for_a_decision(self):
        plan = self.plan(transitions=transitions(to='Ready for review',
                                                 name='Ready for review'))
        self.assertEqual(plan['outcome'], 'needs-decision')
        self.assertEqual(plan['move']['candidates'][0]['to'], 'Ready for review')

    def test_a_done_ticket_needs_the_person_to_reopen_it(self):
        plan = self.plan(issue=issue(status='Done', category='done'))
        self.assertEqual(plan['outcome'], 'needs-decision')
        self.assertIn('done', plan['reason'])

    def test_no_ticket_key_is_invalid(self):
        plan = self.plan(key='', pr=pull_request(title='fix the snackbar'))
        self.assertEqual(plan['outcome'], 'invalid')
        self.assertIn('ticket key', plan['reason'])

    def test_no_issue_facts_is_invalid(self):
        self.assertEqual(self.plan(issue=None)['outcome'], 'invalid')

    def test_the_key_comes_from_the_title_when_it_is_not_given(self):
        self.assertEqual(bratishka_return.ticket_key(pull_request()), 'AW-12')
        self.assertEqual(bratishka_return.ticket_key(pull_request(), 'AW-99'), 'AW-99')
        self.assertEqual(bratishka_return.ticket_key(pull_request(title='no key')), '')


class TestReasonShape(unittest.TestCase):
    """The reason is the clause; the engine owns the formula (case 1, defect 1)."""

    def test_a_clause_without_the_formula_is_kept_whole(self):
        self.assertEqual(bratishka_return.reason_clause(REASON), REASON)

    def test_the_english_formula_and_its_colon_are_cut_off(self):
        for formula in ('A human should do this task, not the bot, because',
                        'This task needs to be handled by a human rather than a bot, '
                        'because'):
            with self.subTest(formula=formula):
                self.assertEqual(bratishka_return.reason_clause(formula + ': ' + REASON),
                                 REASON)

    def test_the_russian_formula_is_cut_off_too(self):
        formula = 'Эту задачу должен выполнить человек, а не бот, потому что'
        self.assertEqual(bratishka_return.reason_clause(formula + ' — ' + 'нужно решение'),
                         'нужно решение')

    def test_a_reason_that_is_only_the_formula_leaves_no_clause(self):
        self.assertEqual(
            bratishka_return.reason_clause('A human should do this task, not the bot, '
                                           'because:'), '')
        self.assertEqual(bratishka_return.reason_clause(''), '')

    def test_a_wrapped_reason_is_not_wrapped_twice_in_either_comment(self):
        formula = 'A human should do this task, not the bot, because'
        plan = bratishka_return.plan(
            pull_request(), 'AW-12', issue(), transitions(), config(),
            formula + ': ' + REASON, active_tasks=[])
        self.assertEqual(plan['comments']['pr'].count('A human should do this task'),
                         1)
        self.assertEqual(plan['comments']['ticket'].count('A human should do this '
                                                          'task'), 1)
        self.assertEqual(plan['comments']['pr'].count(REASON), 1)

    def test_the_composers_themselves_never_double_the_formula(self):
        text = 'A human should do this task, not the bot, because: ' + REASON
        for body in (bratishka_return.compose_pr_comment(pull_request(), 'AW-12', '',
                                                         text),
                     bratishka_return.compose_ticket_comment(pull_request(), text)):
            with self.subTest(body=body[:20]):
                self.assertEqual(body.count('because'), 1)
                self.assertIn(REASON, body)


class TestLanguages(unittest.TestCase):
    """The close comment is English; the ticket comment follows the config."""

    def plan(self, **overrides):
        values = {'pr': pull_request(), 'key': 'AW-12', 'issue': issue(),
                  'transitions': transitions(), 'config': config(),
                  'reason': REASON, 'active_tasks': []}
        values.update(overrides)
        return bratishka_return.plan(**values)

    def test_both_comments_default_to_english(self):
        plan = self.plan()
        self.assertEqual(plan['language'], {'pr': 'en', 'ticket': 'en'})
        self.assertTrue(plan['comments']['ticket'].startswith(
            'A human should do this task, not the bot, because:'))
        self.assertEqual(plan['warnings'], [])

    def test_a_russian_ticket_comment_keeps_the_close_comment_english(self):
        block = config()
        block['return']['commentLanguage'] = 'ru'
        plan = self.plan(config=block, reason_ticket='нужно решение по вёрстке')
        self.assertEqual(plan['language'], {'pr': 'en', 'ticket': 'ru'})
        self.assertIn('потому что', plan['comments']['ticket'])
        self.assertIn('нужно решение по вёрстке', plan['comments']['ticket'])
        self.assertIn('закрыт без слияния', plan['comments']['ticket'])
        self.assertIn('A human should do this task, not the bot, because:',
                      plan['comments']['pr'])
        self.assertNotIn('потому что', plan['comments']['pr'])
        self.assertIn(REASON, plan['comments']['pr'])

    def test_the_run_may_name_the_language_without_the_config(self):
        self.assertEqual(self.plan(language='ru', reason_ticket='x')['language']['ticket'],
                         'ru')

    def test_the_ticket_reason_falls_back_to_the_close_reason_in_english(self):
        plan = self.plan(reason_ticket='')
        self.assertIn(REASON, plan['comments']['ticket'])

    def test_a_language_the_engine_cannot_write_is_english_and_a_warning(self):
        plan = self.plan(language='de')
        self.assertEqual(plan['language']['ticket'], 'en')
        self.assertIn('ticket-language-unsupported', plan['warnings'])


class TestLabelOverrides(unittest.TestCase):
    """What the run chose replaces the config's lists (case 1, defect 3)."""

    def test_the_config_lists_are_the_default(self):
        ops = bratishka_return.label_ops(['bratishka-wallet'], config())
        self.assertEqual(ops['remove'], ['bratishka-wallet'])

    def test_a_run_choice_replaces_a_configured_list(self):
        ops = bratishka_return.label_ops(['bratishka-wallet'], config(),
                                         add=['human-only', 'manual'],
                                         remove=['bratishka-wallet', 'bug'])
        self.assertEqual(ops['add'], ['human-only', 'manual'])
        self.assertEqual(ops['remove'], ['bratishka-wallet'])
        self.assertEqual(ops['not_present'], ['bug'])

    def test_no_choice_keeps_the_configured_operations(self):
        self.assertEqual(bratishka_return.label_overrides(),
                         {'add': None, 'remove': None})

    def test_the_flags_are_returned_as_the_run_choice(self):
        self.assertEqual(bratishka_return.label_overrides(['human-only'],
                                                          ['bratishka-wallet']),
                         {'add': ['human-only'], 'remove': ['bratishka-wallet']})

    def test_a_blank_label_and_a_label_in_both_lists_are_invalid_config(self):
        for add, remove in ((['  '], None), (None, ['']), (['x'], ['x'])):
            with self.subTest(add=add, remove=remove):
                with self.assertRaises(bratishka_config.ConfigError) as ctx:
                    bratishka_return.label_overrides(add, remove)
                self.assertEqual(ctx.exception.kind, 'invalid_config')


class TestLabelOps(unittest.TestCase):
    def test_only_the_operations_that_change_something_are_issued(self):
        ops = bratishka_return.label_ops(['human-only'], config())
        self.assertEqual(ops['add'], [])
        self.assertEqual(ops['remove'], [])
        self.assertEqual(ops['already_present'], ['human-only'])
        self.assertEqual(ops['not_present'], ['bratishka-wallet'])

    def test_both_operations_are_issued_when_both_are_outstanding(self):
        ops = bratishka_return.label_ops(['bratishka-wallet', 'bug'], config())
        self.assertEqual(ops['add'], ['human-only'])
        self.assertEqual(ops['remove'], ['bratishka-wallet'])


class TestIssueShapes(unittest.TestCase):
    def test_a_raw_issue_answer_is_accepted(self):
        payload = issue()
        self.assertIs(bratishka_return.issue_payload(payload, 'AW-12'), payload)

    def test_a_keyed_issue_map_is_accepted(self):
        payload = issue()
        self.assertIs(bratishka_return.issue_payload({'AW-12': payload}, 'AW-12'), payload)

    def test_anything_else_is_no_facts(self):
        self.assertIsNone(bratishka_return.issue_payload({'AW-12': {'x': 1}}, 'AW-12'))
        self.assertIsNone(bratishka_return.issue_payload([], 'AW-12'))
        self.assertIsNone(bratishka_return.issue_payload(None, 'AW-12'))


class TestIssueUrl(unittest.TestCase):
    def test_a_direct_url_is_used_as_it_is(self):
        self.assertEqual(bratishka_return.issue_url(issue()), 'https://tracker/AW-12')

    def test_a_rest_self_becomes_the_browse_url(self):
        payload = issue()
        del payload['url']
        payload['self'] = 'https://jira.example/rest/api/3/issue/10001'
        self.assertEqual(bratishka_return.issue_url(payload),
                         'https://jira.example/browse/AW-12')

    def test_anything_that_is_not_a_rest_path_is_left_alone(self):
        payload = issue()
        del payload['url']
        payload['self'] = 'https://jira.example/browse/AW-12'
        self.assertEqual(bratishka_return.issue_url(payload),
                         'https://jira.example/browse/AW-12')
        self.assertEqual(bratishka_return.issue_url(None), '')


class FakeGh:
    def __init__(self, pr, comments=None):
        self._pr = pr
        self._comments = comments or []
        self.closed = []

    def repo_slug(self):
        return 'o/r'

    def pr(self, repo, number):
        return self._pr

    def issue_comments(self, repo, number):
        return self._comments

    def close_pr(self, repo, number, comment=None, delete_branch=False):
        self.closed.append({'number': number, 'comment': comment,
                            'delete_branch': delete_branch})


class TestCli(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)
        self.write_config({})
        self.facts = self.write_json('issue.json', issue())
        self.moves = self.write_json('transitions.json', {'AW-12': transitions()})

    def write_config(self, document):
        path = Path(self.repo.name) / '.artel' / 'config.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        document = dict(document)
        document.setdefault('bratishka', {'return': {'removeLabels': ['bratishka-wallet']}})
        path.write_text(json.dumps(document), encoding='utf-8')

    def write_json(self, name, payload):
        path = Path(self.repo.name) / name
        path.write_text(json.dumps(payload), encoding='utf-8')
        return str(path)

    def run_return(self, extra=(), gh=None):
        argv = ['return-pr', '--repo', self.repo.name, '--pr', '7',
                '--issue', self.facts, '--transitions', self.moves] + list(extra)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = bratishka.main(argv, gh=gh or FakeGh(pull_request()))
        return code, json.loads(out.getvalue())

    def test_without_a_reason_nothing_is_planned(self):
        gh = FakeGh(pull_request())
        code, out = self.run_return(gh=gh)
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'reason_required')
        self.assertEqual(gh.closed, [])

    def test_without_yes_the_plan_is_printable_and_nothing_is_closed(self):
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason', REASON], gh=gh)
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'confirmation_required')
        plan = out['error']['plan']
        self.assertEqual(plan['outcome'], 'ready')
        self.assertIn(REASON, plan['comments']['pr'])
        self.assertEqual(gh.closed, [])

    def test_yes_closes_the_pull_request_with_the_composed_comment(self):
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason', REASON, '--yes'], gh=gh)
        self.assertEqual(code, 0)
        self.assertTrue(out['data']['closed'])
        self.assertEqual(len(gh.closed), 1)
        self.assertEqual(gh.closed[0]['number'], 7)
        self.assertIn(REASON, gh.closed[0]['comment'])
        self.assertIn(bratishka_return.MARKER, gh.closed[0]['comment'])
        self.assertFalse(gh.closed[0]['delete_branch'])
        self.assertEqual(out['data']['status'], {'from': 'Code Review', 'to': 'To Do'})
        self.assertEqual(out['data']['labels']['add'], ['human-only'])

    def test_the_journal_records_the_hand_back(self):
        self.run_return(['--reason', REASON, '--yes'], gh=FakeGh(pull_request()))
        journal = (Path(self.repo.name) / '.artel' / 'run' / 'bratishka' /
                   date.today().isoformat() / 'journal.md')
        self.assertIn('return-pr', journal.read_text(encoding='utf-8'))
        self.assertIn('#7', journal.read_text(encoding='utf-8'))

    def test_a_reason_file_is_read_and_a_missing_one_stops(self):
        path = Path(self.repo.name) / 'reason.md'
        path.write_text(REASON, encoding='utf-8')
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason-file', str(path), '--yes'], gh=gh)
        self.assertEqual(code, 0)
        self.assertIn(REASON, gh.closed[0]['comment'])

        code, out = self.run_return(['--reason-file', str(Path(self.repo.name) / 'nope.md'),
                                     '--yes'])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'missing_config')

    def test_a_closed_hand_back_finishes_without_closing_again(self):
        gh = FakeGh(pull_request(state='CLOSED'),
                    [{'body': 'x\n\n' + bratishka_return.MARKER}])
        code, out = self.run_return(['--reason', REASON, '--yes'], gh=gh)
        self.assertEqual(code, 0)
        self.assertFalse(out['data']['closed'])
        self.assertEqual(gh.closed, [])
        self.assertEqual(out['data']['labels']['remove'], ['bratishka-wallet'])

    def test_a_merged_pull_request_is_refused(self):
        gh = FakeGh(pull_request(state='MERGED'))
        code, out = self.run_return(['--reason', REASON, '--yes'], gh=gh)
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'not-open')
        self.assertEqual(gh.closed, [])

    def test_a_missing_facts_file_is_a_configuration_error(self):
        self.facts = str(Path(self.repo.name) / 'missing.json')
        code, out = self.run_return(['--reason', REASON, '--yes'])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'missing_config')

    def test_a_non_github_adapter_refuses_before_reading(self):
        self.write_config({'vcs': {'adapter': 'bitbucket-mcp'}})
        code, out = self.run_return(['--reason', REASON, '--yes'])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'adapter_not_github')

    def test_a_status_the_person_chose_overrides_the_aliases(self):
        self.moves = self.write_json('transitions.json', [
            {'id': '21', 'name': 'Send back', 'to': {'name': 'Backlog'}}])
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason', REASON, '--status', 'Backlog', '--yes'],
                                    gh=gh)
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['status']['to'], 'Backlog')
        self.assertEqual(out['data']['move']['transition_id'], '21')

    def test_pr_takes_one_number(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = bratishka.main(['return-pr', '--pr', '7,8'], gh=FakeGh(pull_request()))
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(out.getvalue())['error']['kind'], 'invalid_argument')

    def test_a_ticket_language_needs_its_own_reason(self):
        self.write_config({'bratishka': {'return': {'commentLanguage': 'ru'}}})
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason', REASON, '--yes'], gh=gh)
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['kind'], 'reason_required')
        self.assertIn('--reason-file-ticket', out['error']['message'])
        self.assertEqual(gh.closed, [])

    def test_the_ticket_reason_file_feeds_the_russian_comment(self):
        self.write_config({'bratishka': {'return': {'commentLanguage': 'ru'}}})
        path = Path(self.repo.name) / 'reason-ru.md'
        path.write_text('требования надо уточнить', encoding='utf-8')
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason', REASON, '--reason-file-ticket',
                                     str(path), '--yes'], gh=gh)
        self.assertEqual(code, 0)
        data = out['data']
        self.assertEqual(data['language'], {'pr': 'en', 'ticket': 'ru'})
        self.assertIn('требования надо уточнить', data['comments']['ticket'])
        self.assertIn(REASON, gh.closed[0]['comment'])
        self.assertNotIn('требования надо уточнить', gh.closed[0]['comment'])

    def test_a_reason_carrying_the_formula_is_not_doubled(self):
        gh = FakeGh(pull_request())
        formula = ('This task needs to be handled by a human rather than a bot, '
                   'because')
        code, out = self.run_return(['--reason', formula + ': ' + REASON, '--yes'], gh=gh)
        self.assertEqual(code, 0)
        self.assertEqual(gh.closed[0]['comment'].count('because'), 1)
        self.assertIn(REASON, gh.closed[0]['comment'])

    def test_the_label_flags_need_no_config_edit(self):
        self.write_config({})
        gh = FakeGh(pull_request())
        code, out = self.run_return(['--reason', REASON, '--add-label', 'human-only',
                                     '--remove-label', 'bratishka-wallet', '--yes'],
                                    gh=gh)
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['labels']['add'], ['human-only'])
        self.assertEqual(out['data']['labels']['remove'], ['bratishka-wallet'])

    def test_the_label_flags_replace_the_configured_lists(self):
        self.write_config({'bratishka': {'return': {'removeLabels': ['bot-work']}}})
        code, out = self.run_return(['--reason', REASON, '--remove-label',
                                     'bratishka-wallet'], gh=FakeGh(pull_request()))
        self.assertEqual(code, 1)
        self.assertEqual(out['error']['plan']['labels']['remove'], ['bratishka-wallet'])
        self.assertEqual(out['error']['plan']['labels']['not_present'], [])

    def test_a_blank_label_flag_is_a_configuration_error(self):
        code, out = self.run_return(['--reason', REASON, '--remove-label', ' ',
                                     '--yes'])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')


if __name__ == '__main__':
    unittest.main()
