"""The OpenCode dispatch-model resolver: scripts/models.py.

Spec: docs/superpowers/specs/2026-10-07-opencode-model-selection-design.md (gitignored).
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / 'scripts' / 'models.py'

sys.path.insert(0, str(ROOT / 'scripts'))
import models  # noqa: E402


def run_cli(*args, cwd=None):
    proc = subprocess.run([sys.executable, str(SCRIPT)] + list(args),
                          capture_output=True, text=True, cwd=cwd)
    return proc.returncode, json.loads(proc.stdout)


class ResolverCase(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)

    def write_config(self, config):
        path = Path(self.repo.name) / '.artel' / 'config.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(config), encoding='utf-8')

    def resolve(self, site, repo=None):
        return run_cli('resolve', '--site', site, '--repo', repo or self.repo.name)


class TestResolve(ResolverCase):
    def test_every_fixed_site_resolves(self):
        sites = {'implementer': {'light': 'p/light', 'full': 'p/full', 'fix': 'p/fix',
                                 'stepUp': 'p/step-up'},
                 'reviewer': {'task': 'p/task', 'phase': 'p/phase', 'reReview': 'p/review',
                              'plan': 'p/plan', 'deepReview': 'p/deep'},
                 'planner': {'default': 'p/planner-default', 'plan': 'p/planner-plan',
                             'tasklist': 'p/planner-tasklist', 'research': 'p/planner-research',
                             'analysis': 'p/planner-analysis'},
                 'pr-description': 'p/pr-description'}
        self.write_config({'models': {'opencode': dict(sites, agents={'qa': 'p/qa'})}})
        expected = {'implementer.light': 'p/light', 'implementer.full': 'p/full',
                    'implementer.fix': 'p/fix', 'implementer.stepUp': 'p/step-up',
                    'reviewer.task': 'p/task', 'reviewer.phase': 'p/phase',
                    'reviewer.reReview': 'p/review', 'reviewer.plan': 'p/plan',
                    'reviewer.deepReview': 'p/deep',
                    'planner.default': 'p/planner-default', 'planner.plan': 'p/planner-plan',
                    'planner.tasklist': 'p/planner-tasklist',
                    'planner.research': 'p/planner-research',
                    'planner.analysis': 'p/planner-analysis',
                    'pr-description': 'p/pr-description',
                    'agents.qa': 'p/qa'}
        for site, model in expected.items():
            code, out = self.resolve(site)
            self.assertEqual(code, 0, site)
            self.assertTrue(out['ok'], site)
            self.assertEqual(out['data'], {'site': site, 'model': model})

    def test_a_variant_resolves_verbatim(self):
        self.write_config({'models': {'opencode': {'reviewer': {'task': 'p/m#xhigh'}}}})
        code, out = self.resolve('reviewer.task')
        self.assertEqual((code, out['data']['model']), (0, 'p/m#xhigh'))

    def test_unset_site_is_null(self):
        self.write_config({'models': {'opencode': {'reviewer': {'task': 'p/task'}}}})
        code, out = self.resolve('reviewer.phase')
        self.assertEqual(code, 0)
        self.assertIsNone(out['data']['model'])

    def test_missing_config_is_null(self):
        code, out = self.resolve('reviewer.task')
        self.assertEqual((code, out['data']['model']), (0, None))

    def test_reserved_agent_names_are_ignored(self):
        self.write_config({'models': {'opencode': {'agents': {
            'implementer': 'p/x', 'reviewer': 'p/y'}}}})
        for name in ('implementer', 'reviewer'):
            code, out = self.resolve('agents.' + name)
            self.assertEqual(code, 0, name)
            self.assertIsNone(out['data']['model'], name)

    def test_the_forecast_site_is_gone(self):
        code, out = self.resolve('reviewForecaster')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')
        self.assertIn('unknown site: reviewForecaster', out['error']['message'])

    def test_unknown_keys_are_ignored(self):
        self.write_config({'models': {'opencode': {
            'claude-code': {'anything': True},
            'implementer': {'light': 'p/light'}}}})
        code, out = self.resolve('reviewer.phase')
        self.assertEqual((code, out['data']['model']), (0, None))
        code, out = self.resolve('implementer.light')
        self.assertEqual((code, out['data']['model']), (0, 'p/light'))

    def test_unknown_site_is_invalid_argument(self):
        code, out = self.resolve('reviewer.review')
        self.assertEqual(code, 2)
        self.assertFalse(out['ok'])
        self.assertEqual(out['error']['kind'], 'invalid_argument')
        self.assertIn('unknown site: reviewer.review', out['error']['message'])

    def test_a_site_with_a_trailing_newline_is_invalid_argument(self):
        code, out = run_cli('resolve', '--site', 'agents.qa\n', '--repo', self.repo.name)
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')
        self.assertIn('unknown site', out['error']['message'])

    def test_missing_site_flag_is_invalid_argument(self):
        code, out = run_cli('resolve', '--repo', self.repo.name)
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')

    def test_no_command_is_invalid_argument(self):
        code, out = run_cli()
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')

    def test_unknown_flag_is_invalid_argument(self):
        code, out = run_cli('resolve', '--site', 'reviewer.task', '--wat')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')

    def test_malformed_values_are_invalid_config(self):
        for bad in ('sonnet', 'a/b/c', 'a b/c', '/b', 'a/', 'a/b#', 'a/b#c#d'):
            self.write_config({'models': {'opencode': {'reviewer': {'task': bad}}}})
            code, out = self.resolve('reviewer.task')
            self.assertEqual(code, 2, bad)
            self.assertEqual(out['error']['kind'], 'invalid_config', bad)

    def test_the_grammar_regressions_are_invalid_config(self):
        for bad in ('p/m#high/extra', 'p/m\n'):
            self.write_config({'models': {'opencode': {'reviewer': {'task': bad}}}})
            code, out = self.resolve('reviewer.task')
            self.assertEqual(code, 2, repr(bad))
            self.assertEqual(out['error']['kind'], 'invalid_config', repr(bad))

    def test_non_string_site_value_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'reviewer': {'task': 3}}}})
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_non_object_intermediate_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'reviewer': []}}})
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_null_config_root_is_invalid_config(self):
        self.write_config(None)
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_non_object_models_is_invalid_config(self):
        self.write_config({'models': []})
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_non_object_opencode_is_invalid_config(self):
        self.write_config({'models': {'opencode': []}})
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_non_object_agents_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'agents': []}}})
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_unreadable_config_is_invalid_config(self):
        path = Path(self.repo.name) / '.artel' / 'config.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('{not json', encoding='utf-8')
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')

    def test_repo_defaults_to_the_working_directory(self):
        self.write_config({'models': {'opencode': {'reviewer': {'task': 'p/task'}}}})
        code, out = run_cli('resolve', '--site', 'reviewer.task', cwd=self.repo.name)
        self.assertEqual((code, out['data']['model']), (0, 'p/task'))

    def test_the_config_is_read_at_call_time(self):
        self.write_config({'models': {'opencode': {'reviewer': {'task': 'p/one'}}}})
        _, first = self.resolve('reviewer.task')
        self.write_config({'models': {'opencode': {'reviewer': {'task': 'p/two'}}}})
        _, second = self.resolve('reviewer.task')
        self.assertEqual((first['data']['model'], second['data']['model']), ('p/one', 'p/two'))

    def test_the_envelope_shape(self):
        code, out = self.resolve('reviewer.task')
        self.assertEqual(code, 0)
        self.assertEqual(out['verb'], 'models-resolve')
        self.assertIsInstance(out['elapsed_ms'], int)
        self.assertNotIn('error', out)


class TestCollaborativeReviewerSite(ResolverCase):
    """The collaborative-review skill dispatches its worker through the generic `agents.<name>`
    site; the resolver needs no collaborative-review vocabulary of its own."""

    def test_a_configured_generic_model_resolves(self):
        self.write_config({'models': {'opencode': {'agents': {
            'collaborative-reviewer': 'p/reviewer'}}}})
        code, out = self.resolve('agents.collaborative-reviewer')
        self.assertEqual(code, 0)
        self.assertEqual(out['data'], {'site': 'agents.collaborative-reviewer',
                                       'model': 'p/reviewer'})

    def test_an_unset_generic_model_is_null(self):
        self.write_config({'models': {'opencode': {'agents': {'analyst': 'p/analyst'}}}})
        code, out = self.resolve('agents.collaborative-reviewer')
        self.assertEqual(code, 0)
        self.assertIsNone(out['data']['model'])

    def test_an_invalid_generic_model_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'agents': {
            'collaborative-reviewer': 3}}}})
        code, out = self.resolve('agents.collaborative-reviewer')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')


class TestAdvisorSite(ResolverCase):
    """The advisor resolves through the generic `agents.<name>` site."""

    def test_a_configured_advisor_model_resolves(self):
        self.write_config({'models': {'opencode': {'agents': {
            'advisor': 'p/advisor'}}}})
        code, out = self.resolve('agents.advisor')
        self.assertEqual(code, 0)
        self.assertEqual(out['data'], {'site': 'agents.advisor', 'model': 'p/advisor'})

    def test_an_unset_advisor_model_is_null(self):
        self.write_config({'models': {'opencode': {'reviewer': {'deepReview': 'p/deep'}}}})
        code, out = self.resolve('agents.advisor')
        self.assertEqual((code, out['data']['model']), (0, None))


class TestPlannerFamily(ResolverCase):
    """`planner.<kind>` resolves the kind, then the family's `default`, then null."""

    def test_each_kind_resolves_its_own_value(self):
        self.write_config({'models': {'opencode': {'planner': {
            'default': 'p/default', 'plan': 'p/plan', 'tasklist': 'p/tasklist',
            'research': 'p/research', 'analysis': 'p/analysis'}}}})
        for kind in ('plan', 'tasklist', 'research', 'analysis'):
            code, out = self.resolve('planner.' + kind)
            self.assertEqual(code, 0, kind)
            self.assertEqual(out['data'], {'site': 'planner.' + kind, 'model': 'p/' + kind})

    def test_the_default_site_resolves_directly(self):
        self.write_config({'models': {'opencode': {'planner': {'default': 'p/default'}}}})
        code, out = self.resolve('planner.default')
        self.assertEqual(code, 0)
        self.assertEqual(out['data'], {'site': 'planner.default', 'model': 'p/default'})

    def test_an_unset_kind_falls_back_to_the_family_default(self):
        self.write_config({'models': {'opencode': {'planner': {'default': 'p/default'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual(code, 0)
        self.assertEqual(out['data'], {'site': 'planner.plan', 'model': 'p/default'})

    def test_a_kind_beats_the_family_default(self):
        self.write_config({'models': {'opencode': {'planner': {
            'default': 'p/default', 'plan': 'p/plan'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual((code, out['data']['model']), (0, 'p/plan'))

    def test_an_unset_kind_without_a_default_is_null(self):
        self.write_config({'models': {'opencode': {'planner': {'research': 'p/research'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual(code, 0)
        self.assertIsNone(out['data']['model'])

    def test_no_planner_block_is_null(self):
        self.write_config({'models': {'opencode': {'reviewer': {'task': 'p/task'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual((code, out['data']['model']), (0, None))

    def test_a_malformed_kind_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'planner': {'plan': 'sonnet'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')
        self.assertIn('models.opencode.planner.plan', out['error']['message'])

    def test_a_malformed_default_reached_as_the_fallback_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'planner': {'default': 'sonnet'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')
        self.assertIn('models.opencode.planner.default', out['error']['message'])

    def test_a_malformed_default_a_kind_overrides_is_never_read(self):
        self.write_config({'models': {'opencode': {'planner': {
            'default': 'sonnet', 'plan': 'p/plan'}}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual((code, out['data']['model']), (0, 'p/plan'))

    def test_a_non_object_planner_block_is_invalid_config(self):
        self.write_config({'models': {'opencode': {'planner': 'p/plan'}}})
        code, out = self.resolve('planner.plan')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_config')
        self.assertIn('models.opencode.planner', out['error']['message'])

    def test_a_bare_planner_site_is_invalid_argument(self):
        code, out = self.resolve('planner')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')
        self.assertIn('unknown site: planner', out['error']['message'])

    def test_an_unknown_kind_is_invalid_argument(self):
        code, out = self.resolve('planner.forecast')
        self.assertEqual(code, 2)
        self.assertEqual(out['error']['kind'], 'invalid_argument')
        self.assertIn('unknown site: planner.forecast', out['error']['message'])


class TestPlanningAgentNames(ResolverCase):
    """The analytical agents resolve by their own `planner.<kind>` sites, so their
    `agents.<name>` entries are reserved and ignored, as implementer/reviewer are."""

    NAMES = ('planner', 'task-planner', 'tasklist-writer', 'researcher', 'analyst',
             'vision-writer', 'figma-analyst', 'issue-scout')

    def test_reserved_planning_agent_names_are_ignored(self):
        self.write_config({'models': {'opencode': {'agents': {
            name: 'p/x' for name in self.NAMES}}}})
        for name in self.NAMES:
            code, out = self.resolve('agents.' + name)
            self.assertEqual(code, 0, name)
            self.assertIsNone(out['data']['model'], name)

    def test_an_unreserved_agent_name_still_resolves(self):
        self.write_config({'models': {'opencode': {'agents': {'qa': 'p/qa'}}}})
        code, out = self.resolve('agents.qa')
        self.assertEqual((code, out['data']['model']), (0, 'p/qa'))


class TestValueForm(unittest.TestCase):
    def test_the_value_form(self):
        for good in ('p/m', 'provider/model#variant', 'a-b_c/d.e#f'):
            self.assertTrue(models.value_ok(good), good)
        for bad in ('sonnet', 'a/b/c', 'a b/c', '/b', 'a/', 'a/b#', 'a/b#c#d', '',
                    'p/m#high/extra', 'p/m\n', None, 3):
            self.assertFalse(models.value_ok(bad), bad)


if __name__ == '__main__':
    unittest.main()
