"""The delegation batch grammar: keys, status moves, prompts, close-out.

The engine holds no tracker client, so these are the decisions taken from the
facts a skill gathered -- and the two invariants a batch lives by: every
requested key ends in one outcome, and one bad key never cancels the others.
"""
import contextlib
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
import bratishka_delegate as delegate  # noqa: E402

TRANSITIONS = [
    {'id': '721', 'name': 'In Progress', 'to': {'name': 'In Development'}},
    {'id': '961', 'name': 'Ready for review', 'to': {'name': 'Code Review'}},
]


def issue(summary='Add CSV export', status='To Do', category='new'):
    return {'url': 'https://tracker.example/browse/PROJ-1',
            'fields': {'summary': summary,
                       'description': 'Export the visible rows.',
                       'status': {'name': status, 'statusCategory': {'key': category}}}}


def config(**delegate_values):
    import bratishka_config as cfg
    block = json.loads(json.dumps(cfg.DEFAULTS))
    block['repo'] = 'o/r'
    block['baseRef'] = 'master'
    block['delegate'].update(delegate_values)
    return block


class TestKeys(unittest.TestCase):
    def test_dedupes_and_keeps_the_order_the_person_gave(self):
        self.assertEqual(delegate.parse_keys(['proj-2, PROJ-1', 'PROJ-2']),
                         ['PROJ-2', 'PROJ-1'])

    def test_a_key_with_digits_is_not_delegated_as_a_pr_key(self):
        data = delegate.plan(config(), ['AW2-1'], {'AW2-1': issue()},
                             {'AW2-1': TRANSITIONS}, date(2026, 11, 16))
        self.assertEqual(data['rows'][0]['outcome'], 'invalid')
        self.assertIn('Jira key', data['rows'][0]['reason'])

    def test_the_idempotency_key_is_per_issue(self):
        self.assertEqual(delegate.idempotency_key('PROJ-1'), 'PROJ-1:agent')
        self.assertNotEqual(delegate.idempotency_key('PROJ-1'),
                            delegate.idempotency_key('PROJ-2'))

    def test_a_second_run_of_one_issue_takes_a_date_suffix(self):
        self.assertEqual(delegate.idempotency_key('PROJ-1', date(2026, 11, 16)),
                         'PROJ-1:agent:2026-11-16')


class TestResolveStatus(unittest.TestCase):
    def test_both_intents_resolve_from_the_aliases(self):
        self.assertEqual(delegate.resolve_status(TRANSITIONS, 'start')['transition_id'], '721')
        self.assertEqual(delegate.resolve_status(TRANSITIONS, 'handoff')['transition_id'], '961')

    def test_an_explicit_override_wins(self):
        found = delegate.resolve_status(TRANSITIONS, 'start', override='In Development')
        self.assertEqual(found['transition_id'], '721')
        self.assertEqual(found['outcome'], 'resolved')

    def test_a_typo_never_falls_back_to_the_aliases(self):
        # 'In Review' is not a transition here; the alias 'review' must not rescue it.
        found = delegate.resolve_status(TRANSITIONS, 'start', override='In Review')
        self.assertEqual(found['outcome'], 'needs-decision')
        self.assertEqual(len(found['candidates']), 2, 'the choices are shown')

    def test_two_statuses_matching_the_aliases_is_a_decision(self):
        wide = TRANSITIONS + [{'id': '5', 'name': 'Start', 'to': {'name': 'In Progress'}}]
        found = delegate.resolve_status(wide, 'start')
        self.assertEqual(found['outcome'], 'needs-decision')

    def test_an_issue_already_there_is_skipped(self):
        found = delegate.resolve_status(TRANSITIONS, 'start', current='in development')
        self.assertEqual(found['outcome'], 'skip')

    def test_a_move_backwards_is_confirmed_first(self):
        back = [{'id': '9', 'name': 'Back to To Do', 'to': {'name': 'Ready for review'}}]
        self.assertEqual(delegate.resolve_status(back, 'handoff')['outcome'], 'confirm')

    def test_nothing_matching_stops_with_the_choices(self):
        found = delegate.resolve_status([{'id': '1', 'name': 'Done', 'to': {'name': 'Done'}}],
                                        'start')
        self.assertEqual(found['outcome'], 'needs-decision')
        self.assertEqual(found['candidates'][0]['to'], 'Done')

    def test_an_unknown_intent_is_a_programming_error(self):
        with self.assertRaises(ValueError):
            delegate.resolve_status(TRANSITIONS, 'publish')


class TestPlan(unittest.TestCase):
    def test_every_requested_key_gets_exactly_one_outcome(self):
        issues = {'PROJ-1': issue(), 'PROJ-2': issue(status='Done', category='done')}
        data = delegate.plan(config(), ['PROJ-1', 'PROJ-2', 'PROJ-3'], issues,
                             {'PROJ-1': TRANSITIONS, 'PROJ-2': TRANSITIONS}, date(2026, 11, 16))
        self.assertEqual([row['key'] for row in data['rows']],
                         ['PROJ-1', 'PROJ-2', 'PROJ-3'])
        self.assertEqual(data['rows'][0]['outcome'], 'ready')
        self.assertEqual(data['rows'][1]['outcome'], 'needs-decision')
        self.assertEqual(data['rows'][2]['outcome'], 'invalid')

    def test_one_impossible_key_does_not_cancel_the_batch(self):
        issues = {'PROJ-1': issue(), 'PROJ-2': issue()}
        data = delegate.plan(config(), ['PROJ-1', 'PROJ-2'], issues,
                             {'PROJ-2': TRANSITIONS}, date(2026, 11, 16))
        self.assertEqual([row['outcome'] for row in data['rows']],
                         ['needs-decision', 'ready'])
        self.assertEqual([call['key'] for call in data['spawn_calls']], ['PROJ-2'])

    def test_each_spawn_call_carries_its_own_prompt_and_key(self):
        data = delegate.plan(config(), ['PROJ-1'], {'PROJ-1': issue()},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        call = data['spawn_calls'][0]
        self.assertEqual(call['idempotency_key'], 'PROJ-1:agent')
        self.assertEqual(call['task_kind'], 'agent', 'omitting it silently makes a review')
        self.assertEqual(call['context'], {'jira_task': 'PROJ-1'})
        self.assertNotIn('head_ref', call, 'the bot must create the branch and the PR')
        self.assertIn('PROJ-1', call['prompt'])
        self.assertIn('Add CSV export', call['prompt'])
        self.assertIn('o/r', call['prompt'])
        self.assertEqual(call['repo_url'], 'https://github.com/o/r.git')

    def test_a_typo_in_the_override_stops_that_key_only(self):
        data = delegate.plan(config(startStatus='In Review'), ['PROJ-1'], {'PROJ-1': issue()},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        self.assertEqual(data['rows'][0]['outcome'], 'needs-decision')
        self.assertEqual(data['spawn_calls'], [])
        self.assertIn('start', data['rows'][0]['reason'])

    def test_a_batch_over_the_limit_asks_first(self):
        issues = {'PROJ-{}'.format(n): issue() for n in (1, 2, 3)}
        transitions = {'PROJ-{}'.format(n): TRANSITIONS for n in (1, 2, 3)}
        data = delegate.plan(config(maxBatch=2), sorted(issues), issues, transitions,
                             date(2026, 11, 16))
        self.assertTrue(data['needs_confirmation'])
        self.assertEqual(data['counts'], {'ready': 3})

    def test_the_report_is_one_row_per_key(self):
        data = delegate.plan(config(), ['PROJ-1'], {'PROJ-1': issue()},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        table = delegate.report(data['rows'])
        self.assertEqual(len(table), 1)
        self.assertEqual(table[0][0], 'PROJ-1')
        self.assertEqual(table[0][1], 'ready')
        self.assertEqual(table[0][3], '721 -> In Development')


class TestSpawnCheck(unittest.TestCase):
    def test_a_fresh_spawn_is_new(self):
        found = delegate.spawn_check('PROJ-1', '', {'task_id': 't-3'})
        self.assertEqual((found['outcome'], found['task_id']), ('new', 't-3'))

    def test_deduplicating_into_the_recorded_task_is_a_retry(self):
        found = delegate.spawn_check('PROJ-1', 't-1', {'deduplicated': True, 'task_id': 't-1'})
        self.assertEqual(found['outcome'], 'retry')

    def test_deduplicating_into_another_task_needs_a_decision(self):
        found = delegate.spawn_check('PROJ-1', 't-1', {'deduplicated': True, 'task_id': 't-2'})
        self.assertEqual(found['outcome'], 'needs-decision')
        self.assertIn('t-2', found['reason'])
        self.assertIn('t-1', found['reason'])

    def test_deduplicating_with_nothing_recorded_needs_a_decision(self):
        found = delegate.spawn_check('PROJ-1', '', {'deduplicated': True, 'task_id': 't-2'})
        self.assertEqual(found['outcome'], 'needs-decision')


class TestPreSpawnGate(unittest.TestCase):
    def plan(self, gate):
        return delegate.plan(config(), ['PROJ-1'], {'PROJ-1': issue()},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16), gate=gate)

    def test_an_open_pull_request_blocks_the_spawn(self):
        data = self.plan({'PROJ-1': {'open_prs': [{'number': 7, 'url': 'u'}]}})
        self.assertEqual(data['rows'][0]['outcome'], 'blocked')
        self.assertEqual(data['rows'][0]['prs'][0]['number'], 7)
        self.assertEqual(data['spawn_calls'], [])

    def test_a_recorded_active_task_is_a_decision_not_a_block(self):
        data = self.plan({'PROJ-1': {'tasks': [{'task_id': 't-1', 'status': 'active'}]}})
        self.assertEqual(data['rows'][0]['outcome'], 'needs-decision')
        self.assertIn('t-1', data['rows'][0]['reason'])
        self.assertEqual(data['spawn_calls'], [])

    def test_a_clear_gate_spawns(self):
        data = self.plan({'PROJ-1': {'open_prs': [], 'tasks': []}})
        self.assertEqual(data['rows'][0]['outcome'], 'ready')
        self.assertEqual(len(data['spawn_calls']), 1)

    def test_tasks_that_cannot_be_tied_to_a_key_are_reported_once(self):
        data = self.plan({'_batch': [{'task_id': 't-9', 'status': 'queued',
                                      'initiator': 'someone'}]})
        self.assertEqual(data['rows'][0]['outcome'], 'ready')
        self.assertEqual(data['attribution_gap'],
                         [{'task_id': 't-9', 'status': 'queued', 'initiator': 'someone'}])

    def test_no_gate_reports_no_gap(self):
        self.assertEqual(self.plan(None)['attribution_gap'], [])


class TestBranchScheme(unittest.TestCase):
    def plan_for(self, kind='Task', **delegate_values):
        payload = issue()
        payload['fields']['issuetype'] = {'name': kind}
        return delegate.plan(config(**delegate_values), ['PROJ-1'], {'PROJ-1': payload},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))

    def test_the_branch_carries_the_prefix_and_the_title_drops_it(self):
        row = self.plan_for()['rows'][0]
        self.assertEqual(row['branch'], 'feature/PROJ-1-add-csv-export')
        self.assertEqual(row['title'], 'PROJ-1 add csv export')

    def test_a_bug_takes_the_bugfix_prefix(self):
        self.assertEqual(self.plan_for('Bug')['rows'][0]['branch'],
                         'bugfix/PROJ-1-add-csv-export')

    def test_an_empty_prefix_keeps_the_pre_scheme_name(self):
        self.assertEqual(self.plan_for(branchPrefix='')['rows'][0]['branch'],
                         'PROJ-1-add-csv-export')

    def test_a_one_word_summary_still_makes_a_two_word_slug(self):
        payload = issue(summary='Login')
        payload['fields']['issuetype'] = {'name': 'Task'}
        data = delegate.plan(config(), ['PROJ-1'], {'PROJ-1': payload},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        self.assertEqual(data['rows'][0]['branch'], 'feature/PROJ-1-login-change')
        self.assertIsNotNone(delegate.parse_branch(data['rows'][0]['branch']))

    def test_the_prompt_carries_the_scheme_and_the_numbering_rule(self):
        prompt = ' '.join(self.plan_for()['spawn_calls'][0]['prompt'].split())
        self.assertIn('`feature/<KEY>-<slug>[-v<N>]`', prompt)
        self.assertIn('next attempt number', prompt)
        self.assertIn('stop and report instead of inventing a tail', prompt)

    def test_parse_branch_accepts_the_scheme(self):
        found = delegate.parse_branch('feature/AW-1-add-swap-fee')
        self.assertEqual((found['prefix'], found['key'], found['slug'], found['attempt']),
                         ('feature', 'AW-1', 'add-swap-fee', None))
        self.assertEqual(delegate.parse_branch('feature/AW-1-add-button-v3')['attempt'], 3)
        self.assertEqual(delegate.parse_branch('bugfix/AW-12-null-fee-label')['prefix'], 'bugfix')

    def test_parse_branch_rejects_every_other_tail(self):
        for bad in ('feature/AW-1-add-button-v1', 'feature/AW-1-add-button-v01',
                    'feature/AW-1-one', 'feature/AW-1-a-b-c-d-e-f',
                    'feature/AW-1-Add-Fee', 'feature/AW-1-add--fee', 'feature/AW-1-',
                    'AW-1', 'feature/AW-1-add-fee/'):
            self.assertIsNone(delegate.parse_branch(bad), bad)

    def test_the_title_keeps_the_key_and_spells_the_attempt_number(self):
        self.assertEqual(delegate.title_from_branch('feature/AW-123-add-button-v2'),
                         'AW-123 add button v2')


    def test_a_non_latin_summary_still_makes_a_valid_branch(self):
        payload = issue(summary='Логин')
        payload['fields']['issuetype'] = {'name': 'Task'}
        data = delegate.plan(config(), ['PROJ-1'], {'PROJ-1': payload},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        branch = data['rows'][0]['branch']
        self.assertEqual(branch, 'feature/PROJ-1-change-change')
        self.assertIsNotNone(delegate.parse_branch(branch))

    def test_a_trailing_version_word_is_not_read_as_an_attempt(self):
        payload = issue(summary='Upgrade SDK v1')
        payload['fields']['issuetype'] = {'name': 'Task'}
        data = delegate.plan(config(), ['PROJ-1'], {'PROJ-1': payload},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        parsed = delegate.parse_branch(data['rows'][0]['branch'])
        self.assertIsNotNone(parsed)
        self.assertIsNone(parsed['attempt'])

    def test_no_planned_branch_parses_as_an_attempt(self):
        for summary in ('Login', 'Логин', 'Upgrade SDK v1', 'Fix 09218917'):
            payload = issue(summary=summary)
            payload['fields']['issuetype'] = {'name': 'Task'}
            data = delegate.plan(config(), ['PROJ-1'], {'PROJ-1': payload},
                                 {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
            parsed = delegate.parse_branch(data['rows'][0]['branch'])
            self.assertIsNotNone(parsed, summary)
            self.assertIsNone(parsed['attempt'], summary)

    def test_parse_branch_rejects_the_task_marker_tail(self):
        self.assertIsNone(delegate.parse_branch('feature/AW-1-add-swap-fee-09218917'))

    def test_parse_branch_rejects_a_key_the_metadata_check_refuses(self):
        self.assertIsNone(delegate.parse_branch('feature/AW2-1-add-swap-fee'))

    def test_an_explicit_prefix_is_the_one_the_prompt_names(self):
        prompt = ' '.join(
            self.plan_for('Bug', branchPrefix='feature')['spawn_calls'][0]['prompt'].split())
        self.assertIn('`feature/<KEY>-<slug>[-v<N>]`', prompt)
        self.assertNotIn('`bugfix/<KEY>', prompt)

    def test_a_prefixless_host_still_gets_the_numbering_rule(self):
        prompt = ' '.join(
            self.plan_for(branchPrefix='')['spawn_calls'][0]['prompt'].split())
        self.assertIn('`<KEY>-<slug>[-v<N>]`', prompt)
        self.assertIn('next attempt number', prompt)

    def test_an_unparseable_planned_branch_is_a_defect(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'head': 'feature/PROJ-1-add-csv-export',
                                   'title': 'PROJ-1 add csv export'},
                                  expected_branch='not a branch')
        self.assertEqual(found['outcome'], 'needs-decision')
        self.assertIn('planned', found['branch_defect'])

    def test_the_reviewer_login_compare_is_case_insensitive(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'reviewers': ['OctoCat']},
                                  expect_reviewer='octocat')
        self.assertEqual(found['gaps'], [])


class TestAcceptanceCriteria(unittest.TestCase):
    """The prompt carries the issue's AC when it has any, and never invents any."""

    def plan(self, description, ac_field='', **delegate_values):
        payload = issue()
        payload['fields']['description'] = description
        if ac_field:
            payload['fields'][ac_field] = 'Only the field criterion.'
        return delegate.plan(config(**delegate_values), ['PROJ-1'], {'PROJ-1': payload},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))

    def prompt(self, description, **values):
        return self.plan(description, **values)['spawn_calls'][0]['prompt']

    def test_an_ac_section_becomes_bullets(self):
        prompt = self.prompt('Do it.\n\n## AC\n- first\n- second\n')
        self.assertIn('Acceptance criteria\n- first\n- second', prompt)

    def test_acceptance_criteria_heading_is_read_too(self):
        prompt = self.prompt('Do it.\n\n## Acceptance criteria\n* only one\n')
        self.assertIn('Acceptance criteria\n- only one', prompt)

    def test_no_ac_section_omits_the_block_entirely(self):
        self.assertNotIn('Acceptance criteria', self.prompt('Do it.'))

    def test_an_unnamed_section_is_not_read_as_ac(self):
        self.assertNotIn('Acceptance criteria', self.prompt('Do it.\n\n## Notes\n- no\n'))

    def test_the_configured_field_wins(self):
        prompt = self.prompt('Do it.\n\n## AC\n- from the description\n',
                             ac_field='customfield_10000', acField='customfield_10000')
        self.assertIn('Acceptance criteria\n- Only the field criterion.', prompt)

    def test_rules_are_appended_verbatim_as_bullets(self):
        prompt = self.prompt('Do it.', promptRules=['Edit only `lib/x.arb`.',
                                                    'Run the localization generator.'])
        self.assertIn('- Edit only `lib/x.arb`.', prompt)
        self.assertIn('- Run the localization generator.', prompt)

    def test_no_rules_adds_no_lines(self):
        self.assertNotIn('localization generator', self.prompt('Do it.'))


class TestParseBranchMatrix(unittest.TestCase):
    """The scheme is proven, not asserted: every acceptance and rejection case."""

    ACCEPT = {
        'feature/AW-1-add-swap-fee': ('feature', 'AW-1', 'add-swap-fee', None),
        'bugfix/AW-12-null-fee-label': ('bugfix', 'AW-12', 'null-fee-label', None),
        'feature/AW-1-add-button-v2': ('feature', 'AW-1', 'add-button', 2),
        'feature/AW-1-add-button-v10': ('feature', 'AW-1', 'add-button', 10),
        'AW-1-two-words': ('', 'AW-1', 'two-words', None),
    }
    REJECT = (
        'feature/AW-1-add-button-v1',      # first attempt carries no number
        'feature/AW-1-add-button-v01',     # no leading zero
        'feature/AW-1-Add-Fee',            # uppercase slug
        'feature/AW-1-add--fee',           # double hyphen
        'feature/AW-1--add-fee',           # hyphen at the start of the slug
        'feature/AW-1-add-fee-',           # hyphen at the end of the slug
        'feature/AW-1-one',                # fewer than two slug words
        'feature/AW-1-a-b-c-d-e-f',        # more than five slug words
        'feature/AW-1-add-swap-fee-09218917',  # the 8-hex task marker
        'feature/aw-1-add-swap-fee',       # the key is uppercase in the scheme
        'fix/AW-1-add-swap-fee',           # a prefix outside feature/bugfix
        'feature/AW-1-add-swap-fee/',      # trailing slash
        'AW-1',                            # no slug at all
        '',
    )

    def test_every_accepted_shape_parses(self):
        for branch, expected in self.ACCEPT.items():
            with self.subTest(branch):
                found = delegate.parse_branch(branch)
                self.assertIsNotNone(found)
                self.assertEqual(
                    (found['prefix'], found['key'], found['slug'], found['attempt']),
                    expected)

    def test_every_rejected_shape_is_refused(self):
        for branch in self.REJECT:
            with self.subTest(branch):
                self.assertIsNone(delegate.parse_branch(branch))


class TestCloseoutBodyContract(unittest.TestCase):
    """The body follows the repository template, its language and the empty assignees."""

    TEMPLATE = '## Summary\n<!-- what changed -->\n\n## Testing\n<!-- how it was tested -->\n'

    def closeout(self, body, template=None, language='en', **pr_values):
        pr = {'body': body, 'head': 'feature/PROJ-1-add-csv-export',
              'title': 'PROJ-1 add csv export'}
        pr.update(pr_values)
        return delegate.closeout('PROJ-1', {'status': 'completed'}, pr,
                                 expected_branch='feature/PROJ-1-add-csv-export',
                                 template=template, language=language)

    def test_a_body_that_follows_the_template_has_no_gap(self):
        body = '## Summary\nAdded CSV export.\n\n## Testing\nRan the tests.\n'
        self.assertEqual(self.closeout(body, self.TEMPLATE)['gaps'], [])

    def test_a_body_missing_a_template_heading_is_a_gap(self):
        body = '## Summary\nAdded CSV export.\n'
        found = self.closeout(body, self.TEMPLATE)
        self.assertTrue(found['send_back'])
        self.assertTrue(any('does not follow the repository template' in gap
                            for gap in found['gaps']))

    def test_out_of_order_template_headings_are_a_gap(self):
        body = '## Testing\nRan the tests.\n\n## Summary\nAdded CSV export.\n'
        self.assertTrue(any('does not follow the repository template' in gap
                            for gap in self.closeout(body, self.TEMPLATE)['gaps']))

    def test_an_unfilled_placeholder_is_a_gap(self):
        body = '## Summary\n<!-- what changed -->\n\n## Testing\nRan the tests.\n'
        self.assertTrue(any('unfilled <!-- --> placeholder' in gap
                            for gap in self.closeout(body, self.TEMPLATE)['gaps']))

    def test_without_a_template_the_flag_is_false_and_a_short_body_passes(self):
        found = self.closeout('Added CSV export. Verified locally.')
        self.assertFalse(found['pr_template'])
        self.assertEqual(found['gaps'], [])

    def test_a_body_in_another_language_is_a_gap(self):
        found = self.closeout('Тест пройден.', language='en')
        self.assertTrue(any('not written in en' in gap for gap in found['gaps']))

    def test_a_russian_host_requires_a_russian_body(self):
        found = self.closeout('Added CSV export. Verified locally.', language='ru')
        self.assertTrue(any('not written in ru' in gap for gap in found['gaps']))

    def test_an_assignee_is_a_gap(self):
        found = self.closeout('Added CSV export.', assignees=['octocat'])
        self.assertTrue(any('carries assignees: octocat' in gap for gap in found['gaps']))

    def test_an_empty_assignee_list_is_not_a_gap(self):
        self.assertEqual(self.closeout('Added CSV export.', assignees=[])['gaps'], [])

    def test_an_unrecognised_language_is_not_guessed(self):
        self.assertEqual(self.closeout('Тест пройден.', language='de')['gaps'], [])


class TestNoDefaultReviewer(unittest.TestCase):
    def prompt(self, **delegate_values):
        data = delegate.plan(config(**delegate_values), ['PROJ-1'], {'PROJ-1': issue()},
                             {'PROJ-1': TRANSITIONS}, date(2026, 11, 16))
        return data, data['spawn_calls'][0]['prompt']

    def test_no_login_means_no_reviewer_sentence(self):
        data, prompt = self.prompt()
        self.assertEqual(data['reviewer'], '')
        self.assertNotIn('as the reviewer', prompt)
        self.assertNotIn('requesting user', prompt)
        self.assertIn('Do not put anyone in the assignees', prompt)

    def test_an_explicit_login_is_the_only_reviewer_source(self):
        data, prompt = self.prompt(reviewerLogin='octocat')
        self.assertEqual(data['reviewer'], 'octocat')
        self.assertIn('Request octocat as the reviewer on the pull request.', prompt)
        self.assertIn('Re-request their review after later updates.', prompt)

    def test_the_prompt_carries_the_github_hygiene_rules(self):
        _, prompt = self.prompt()
        flat = ' '.join(prompt.split())
        self.assertIn('Open it as a draft while you work', flat)
        self.assertIn('mark it ready for review', flat)
        self.assertIn('never contain `#`', flat)
        self.assertIn('Write commit messages that include `PROJ-1`', flat)
        self.assertIn('Never leave `FIXME` comments', flat)


class TestCloseout(unittest.TestCase):
    def test_a_red_gate_with_a_pull_request_is_delivered(self):
        task = {'status': 'failed',
                'result_detail': {'error': 'final_tools_gate_not_satisfied'}}
        found = delegate.closeout('PROJ-1', task, {'body': 'body', 'number': 3})
        self.assertEqual(found['outcome'], 'completed')
        self.assertTrue(found['gate_failed'])
        self.assertTrue(found['send_back'], 'the gate is a gap to report')

    def test_a_failed_task_without_a_pull_request_failed(self):
        found = delegate.closeout('PROJ-1', {'status': 'failed'}, None)
        self.assertEqual(found['outcome'], 'failed')
        self.assertIn('no pull request was opened', found['gaps'])

    def test_an_empty_body_is_a_gap_to_send_back(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'}, {'body': '  '})
        self.assertTrue(found['send_back'])
        self.assertIn('the pull-request body is empty', found['gaps'])

    def test_a_configured_reviewer_must_be_on_the_pull_request(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'reviewers': ['someone']},
                                  expect_reviewer='octocat')
        self.assertIn('the reviewer octocat is not requested', found['gaps'])
        self.assertTrue(found['send_back'])

    def test_a_confirmed_reviewer_is_not_a_gap(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'reviewers': ['octocat']},
                                  expect_reviewer='octocat')
        self.assertEqual(found['gaps'], [])
        self.assertFalse(found['send_back'])

    def test_no_configured_reviewer_is_never_a_gap(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'reviewers': []})
        self.assertEqual(found['gaps'], [])

    def test_a_draft_pull_request_is_a_gap(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'draft': True})
        self.assertIn('the pull request is a draft', found['gaps'])
        self.assertTrue(found['send_back'])


class TestBranchCheck(unittest.TestCase):
    def closeout(self, head, title='PROJ-1 add csv export',
                 expected='feature/PROJ-1-add-csv-export'):
        return delegate.closeout('PROJ-1', {'status': 'completed'},
                                 {'body': 'b', 'head': head, 'title': title},
                                 expected_branch=expected)

    def test_a_planned_branch_passes(self):
        self.assertTrue(self.closeout('feature/PROJ-1-add-csv-export')['branch_ok'])

    def test_a_later_attempt_number_passes(self):
        self.assertTrue(self.closeout('feature/PROJ-1-add-csv-export-v3')['branch_ok'])

    def test_an_eight_hex_tail_stops_the_key_without_a_send_back(self):
        found = self.closeout('feature/PROJ-1-add-csv-export-09218917')
        self.assertEqual(found['outcome'], 'needs-decision')
        self.assertFalse(found['send_back'], 'a branch cannot be renamed by continue_task')
        self.assertIn('09218917', found['branch_defect'])

    def test_another_slug_is_a_defect(self):
        self.assertTrue(self.closeout('feature/PROJ-1-add-other-thing')['branch_defect'])

    def test_a_wrong_title_is_a_fix_not_a_defect(self):
        found = self.closeout('feature/PROJ-1-add-csv-export', title='Add CSV')
        self.assertEqual(found['outcome'], 'completed')
        self.assertFalse(found['send_back'])
        self.assertEqual(found['title_fix'], 'PROJ-1 add csv export')

    def test_a_matching_title_needs_no_fix(self):
        self.assertEqual(self.closeout('feature/PROJ-1-add-csv-export')['title_fix'], '')

    def test_a_non_ascii_title_gets_the_ascii_title_fix(self):
        found = self.closeout('feature/PROJ-1-add-csv-export',
                              title='PROJ-1 Добавить экспорт')
        self.assertEqual(found['title_fix'], 'PROJ-1 add csv export')

    def test_an_unknown_head_is_reported_never_guessed(self):
        found = self.closeout('')
        self.assertEqual(found['outcome'], 'needs-decision')
        self.assertIn('head branch is unknown', found['branch_defect'])
        self.assertFalse(found['send_back'])

    def test_no_expected_branch_checks_nothing(self):
        found = delegate.closeout('PROJ-1', {'status': 'completed'},
                                  {'body': 'b', 'head': 'anything', 'title': 'x'},
                                  expected_branch='')
        self.assertTrue(found['branch_ok'])
        self.assertEqual(found['title_fix'], '')


class FakeGh:
    def __init__(self):
        self.calls = []

    def repo_slug(self):
        return 'o/r'


def run(argv, gh=None):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        code = bratishka.main(argv, gh=gh or FakeGh(), dashboard=None)
    return code, json.loads(out.getvalue())


class TestCommands(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)
        self.dir = Path(self.repo.name)

    def write(self, name, payload):
        path = self.dir / name
        path.write_text(json.dumps(payload), encoding='utf-8')
        return str(path)

    def test_plan_command_returns_the_batch_and_the_table(self):
        issues = self.write('issues.json', {'PROJ-1': issue()})
        transitions = self.write('transitions.json', {'PROJ-1': TRANSITIONS})
        code, out = run(['delegate-plan', '--keys', 'PROJ-1', '--issues', issues,
                         '--transitions', transitions], gh=FakeGh())
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['rows'][0]['outcome'], 'ready')
        self.assertEqual(out['data']['table'][0][0], 'PROJ-1')

    def test_plan_without_keys_is_an_argument_error(self):
        code, out = run(['delegate-plan'])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')

    def test_a_missing_fact_file_is_a_config_error(self):
        code, out = run(['delegate-plan', '--keys', 'PROJ-1',
                         '--issues', str(self.dir / 'gone.json')])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'missing_config')

    def test_closeout_command_reads_the_two_files(self):
        task = self.write('task.json', {'status': 'completed'})
        pr = self.write('pr.json', {'body': 'b', 'number': 7})
        code, out = run(['delegate-closeout', '--key', 'PROJ-1', '--task', task,
                         '--pr', pr])
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['outcome'], 'completed')
        self.assertFalse(out['data']['send_back'])


    def test_closeout_command_takes_the_configured_reviewer(self):
        task = self.write('task.json', {'status': 'completed'})
        pr = self.write('pr.json', {'body': 'b', 'number': 7, 'reviewers': []})
        code, out = run(['delegate-closeout', '--key', 'PROJ-1', '--task', task,
                         '--pr', pr, '--reviewer', 'octocat'])
        self.assertEqual(code, 0)
        self.assertTrue(out['data']['send_back'])


    def test_closeout_command_takes_the_planned_branch(self):
        task = self.write('task.json', {'status': 'completed'})
        pr = self.write('pr.json', {'body': 'b', 'number': 7, 'title': 'x',
                                    'head': 'feature/PROJ-1-add-something-else'})
        code, out = run(['delegate-closeout', '--key', 'PROJ-1', '--task', task,
                         '--pr', pr, '--branch', 'feature/PROJ-1-add-csv-export'])
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['outcome'], 'needs-decision')


    def test_a_missing_gate_file_is_a_config_error(self):
        issues_file = self.write('issues.json', {'PROJ-1': issue()})
        code, out = run(['delegate-plan', '--keys', 'PROJ-1', '--issues', issues_file,
                         '--gate', str(self.dir / 'gone.json')])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'missing_config')

    def test_a_gate_file_that_is_not_an_object_is_refused(self):
        issues_file = self.write('issues.json', {'PROJ-1': issue()})
        gate = self.write('gate.json', [1, 2])
        code, out = run(['delegate-plan', '--keys', 'PROJ-1', '--issues', issues_file,
                         '--gate', gate])
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')


    def test_spawn_command_flags_a_surprise_task(self):
        spawn = self.write('spawn.json', {'deduplicated': True, 'task_id': 't-2'})
        code, out = run(['delegate-spawn', '--key', 'PROJ-1', '--recorded', 't-1',
                         '--spawn', spawn])
        self.assertEqual(code, 0)
        self.assertEqual(out['data']['outcome'], 'needs-decision')


    def test_a_gate_file_that_is_null_is_refused(self):
        issues_file = self.write('issues.json', {'PROJ-1': issue()})
        gate = self.write('gate.json', None)
        code, out = run(['delegate-plan', '--keys', 'PROJ-1', '--issues', issues_file,
                         '--gate', gate])
        self.assertEqual((code, out['error']['kind']), (2, 'invalid_config'))

    def test_a_gate_whose_open_prs_is_not_a_list_is_refused(self):
        issues_file = self.write('issues.json', {'PROJ-1': issue()})
        gate = self.write('gate.json', {'PROJ-1': {'open_prs': {'number': 7}}})
        code, out = run(['delegate-plan', '--keys', 'PROJ-1', '--issues', issues_file,
                         '--gate', gate])
        self.assertEqual((code, out['error']['kind']), (2, 'invalid_config'))

    def test_a_gate_batch_entry_that_is_not_an_object_is_refused(self):
        issues_file = self.write('issues.json', {'PROJ-1': issue()})
        gate = self.write('gate.json', {'_batch': ['t-1']})
        code, out = run(['delegate-plan', '--keys', 'PROJ-1', '--issues', issues_file,
                         '--gate', gate])
        self.assertEqual((code, out['error']['kind']), (2, 'invalid_config'))

    def test_spawn_without_an_answer_file_is_refused(self):
        code, out = run(['delegate-spawn', '--key', 'PROJ-1'])
        self.assertEqual((code, out['error']['kind']), (2, 'missing_config'))

    def test_a_spawn_answer_without_a_task_id_is_refused(self):
        spawn = self.write('spawn.json', {'deduplicated': True})
        code, out = run(['delegate-spawn', '--key', 'PROJ-1', '--spawn', spawn])
        self.assertEqual((code, out['error']['kind']), (2, 'invalid_config'))


class TestDelegateSkillContract(unittest.TestCase):
    def text(self):
        return (ROOT / 'skills/artel-bratishka-delegate/SKILL.md').read_text(encoding='utf-8')

    def test_the_reviewer_has_no_fallback(self):
        text = self.text()
        self.assertIn('no reviewer is requested', text)
        self.assertNotIn('--jq .login', text)

    def test_the_pre_spawn_gate_is_named(self):
        text = self.text()
        self.assertIn('--gate', text)
        self.assertIn('attribution_gap', text)

    def test_the_spawn_answer_is_judged(self):
        self.assertIn('delegate-spawn', self.text())

    def test_the_returned_task_id_is_recorded_after_the_verdict(self):
        self.assertIn('Record the returned id only when', self.text())

    def test_an_unread_gate_is_never_a_clear_gate(self):
        self.assertIn('never a clear gate', self.text())

    def test_every_pull_request_command_names_the_repository(self):
        text = self.text()
        self.assertIn('gh pr edit <n> --repo <repo>', text)
        self.assertIn('gh pr view <n> --repo <repo>', text)

    def test_the_closeout_reads_the_branch_back(self):
        text = self.text()
        self.assertIn('--branch', text)
        self.assertIn('needs-decision', text)


class TestDocs(unittest.TestCase):
    def test_the_contract_has_a_delegating_section(self):
        text = (ROOT / 'docs/bratishka-duty.md').read_text(encoding='utf-8')
        self.assertIn('## Delegating a ticket', text)
        self.assertIn('/artel-bratishka-delegate', text)

    def test_the_skill_exists_with_its_folder_name(self):
        skill = ROOT / 'skills/artel-bratishka-delegate/SKILL.md'
        self.assertTrue(skill.is_file())
        head = skill.read_text(encoding='utf-8').split('---')[1]
        self.assertIn('name: artel-bratishka-delegate', head)

    def test_the_skill_cites_the_status_resolution(self):
        text = (ROOT / 'skills/artel-bratishka-delegate/SKILL.md').read_text(encoding='utf-8')
        self.assertIn('docs/tracker-status.md', text)


if __name__ == '__main__':
    unittest.main()
