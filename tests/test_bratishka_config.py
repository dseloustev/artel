"""The bratishka config block and the date-templated testing-PR names."""
import json
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import bratishka_config as cfg  # noqa: E402


class ConfigCase(unittest.TestCase):
    def setUp(self):
        self.repo = tempfile.TemporaryDirectory()
        self.addCleanup(self.repo.cleanup)

    def write(self, payload):
        path = Path(self.repo.name) / '.artel' / 'config.json'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload), encoding='utf-8')
        return path


class TestLoad(ConfigCase):
    def test_missing_file_is_defaults(self):
        self.assertEqual(cfg.load(self.repo.name), cfg.DEFAULTS)

    def test_invalid_json(self):
        path = Path(self.repo.name) / '.artel' / 'config.json'
        path.parent.mkdir(parents=True)
        path.write_text('{', encoding='utf-8')
        with self.assertRaises(cfg.ConfigError) as ctx:
            cfg.load(self.repo.name)
        self.assertEqual(ctx.exception.kind, 'invalid_config')

    def test_bratishka_is_not_an_object(self):
        self.write({'bratishka': []})
        with self.assertRaises(cfg.ConfigError):
            cfg.load(self.repo.name)

    def test_a_bad_key_type_names_the_key(self):
        self.write({'bratishka': {'qaLogins': 'alex'}})
        with self.assertRaises(cfg.ConfigError) as ctx:
            cfg.load(self.repo.name)
        self.assertIn('qaLogins', ctx.exception.message)

    def test_a_bad_adapter_is_refused(self):
        self.write({'bratishka': {'spawn': {'adapter': 'carrier-pigeon'}}})
        with self.assertRaises(cfg.ConfigError) as ctx:
            cfg.load(self.repo.name)
        self.assertIn('spawn.adapter', ctx.exception.message)

    def test_a_partial_block_keeps_the_defaults(self):
        self.write({'bratishka': {'repo': 'o/r'}})
        block = cfg.load(self.repo.name)
        self.assertEqual(block['repo'], 'o/r')
        self.assertEqual(block['botLogin'], 'bratishka-bot')
        self.assertEqual(block['spawn']['adapter'], 'manual')

    def test_dashboard_url_loses_the_trailing_slash(self):
        self.write({'bratishka': {'dashboardUrl': 'https://b.example/'}})
        self.assertEqual(cfg.load(self.repo.name)['dashboardUrl'], 'https://b.example')

    def test_the_delegate_block_defaults_to_intent_resolution(self):
        block = cfg.load(self.repo.name)['delegate']
        self.assertEqual(block['startStatus'], '', 'empty means resolve from the aliases')
        self.assertEqual(block['handoffStatus'], '')
        self.assertEqual(block['reviewerLogin'], '')
        self.assertEqual(block['maxBatch'], 5)

    def test_a_delegate_section_overrides_key_by_key(self):
        self.write({'bratishka': {'delegate': {'startStatus': 'In Development'}}})
        block = cfg.load(self.repo.name)['delegate']
        self.assertEqual(block['startStatus'], 'In Development')
        self.assertEqual(block['handoffStatus'], '')
        self.assertEqual(block['maxBatch'], 5)

    def test_a_delegate_status_must_be_a_string(self):
        self.write({'bratishka': {'delegate': {'handoffStatus': 3}}})
        with self.assertRaises(cfg.ConfigError) as ctx:
            cfg.load(self.repo.name)
        self.assertIn('delegate.handoffStatus', ctx.exception.message)

    def test_a_delegate_batch_size_must_be_a_positive_integer(self):
        for value in (0, -1, '5', True, 5.0):
            with self.subTest(value=value):
                self.write({'bratishka': {'delegate': {'maxBatch': value}}})
                with self.assertRaises(cfg.ConfigError) as ctx:
                    cfg.load(self.repo.name)
                self.assertIn('delegate.maxBatch', ctx.exception.message)


class TestReturnBlock(ConfigCase):
    """`bratishka.return`: the hand-back's status, labels and comment language."""

    def test_the_block_defaults_are_the_documented_ones(self):
        block = cfg.load(self.repo.name)['return']
        self.assertEqual(block['status'], '')
        self.assertEqual(block['addLabels'], ['human-only'])
        self.assertEqual(block['removeLabels'], [])
        self.assertEqual(block['commentLanguage'], '', 'empty means language.pr')

    def test_the_ticket_comment_language_is_a_string_and_a_known_language(self):
        for value in ('en', 'ru', ''):
            with self.subTest(value=value):
                self.write({'bratishka': {'return': {'commentLanguage': value}}})
                self.assertEqual(cfg.load(self.repo.name)['return']['commentLanguage'],
                                 value)

    def test_an_unknown_language_and_a_wrong_type_are_invalid_config(self):
        for value in ('de', 'ru-RU', 3, None):
            with self.subTest(value=value):
                self.write({'bratishka': {'return': {'commentLanguage': value}}})
                if value is None:
                    # A null counts as absent, like a missing key.
                    self.assertEqual(cfg.load(self.repo.name)['return']
                                     ['commentLanguage'], '')
                    continue
                with self.assertRaises(cfg.ConfigError) as ctx:
                    cfg.load(self.repo.name)
                self.assertEqual(ctx.exception.kind, 'invalid_config')
                self.assertIn('return.commentLanguage', ctx.exception.message)

    def test_the_language_lists_are_the_ones_the_docs_name(self):
        self.assertEqual(cfg.RETURN_LANGUAGES, ('en', 'ru'))


class TestTestingTicketKey(ConfigCase):
    def test_ticket_key_defaults_empty(self):
        self.assertEqual(cfg.load(self.repo.name)['testingPr']['ticketKey'], '')

    def test_a_ticket_key_must_be_a_jira_key(self):
        for value in ('AW-1', 'PROJ-123'):
            with self.subTest(value=value):
                self.write({'bratishka': {'testingPr': {'ticketKey': value}}})
                self.assertEqual(cfg.load(self.repo.name)['testingPr']['ticketKey'], value)
        for value in ('aw-1', 'AW1', 'AW-', 'AW-1: x'):
            with self.subTest(value=value):
                self.write({'bratishka': {'testingPr': {'ticketKey': value}}})
                with self.assertRaises(cfg.ConfigError) as ctx:
                    cfg.load(self.repo.name)
                self.assertIn('testingPr.ticketKey', ctx.exception.message)

    def test_testing_name_prefixes_title_and_branch(self):
        block = json.loads(json.dumps(cfg.DEFAULTS))
        block['testingPr']['ticketKey'] = 'AW-1'
        self.assertEqual(cfg.testing_name(block, 'titleTemplate', date(2026, 11, 3)),
                         'AW-1 Testing 03-11-26')
        self.assertEqual(cfg.testing_name(block, 'branchTemplate', date(2026, 11, 3)),
                         'feature/AW-1-testing-03-11-26')

    def test_testing_date_reads_a_keyed_title_and_branch(self):
        block = json.loads(json.dumps(cfg.DEFAULTS))
        block['testingPr']['ticketKey'] = 'AW-1'
        self.assertEqual(cfg.testing_date('AW-1 Testing 03-11-26', '', block),
                         date(2026, 11, 3))
        self.assertEqual(
            cfg.testing_date('whatever', 'feature/AW-1-testing-03-11-26', block),
            date(2026, 11, 3))

    def test_match_testing_name_accepts_the_configured_key(self):
        block = json.loads(json.dumps(cfg.DEFAULTS))
        block['testingPr']['ticketKey'] = 'AW-1'
        self.assertIsNotNone(cfg.match_testing_name(
            block, 'Testing {dd}-{mm}-{yy}', 'AW-1 Testing 03-11-26', 'title'))
        self.assertIsNotNone(cfg.match_testing_name(
            block, 'feature/testing-{dd}-{mm}-{yy}',
            'feature/AW-1-testing-03-11-26', 'branch'))


class TestTemplates(unittest.TestCase):
    def test_render(self):
        self.assertEqual(cfg.render('Testing {dd}-{mm}-{yy}', date(2026, 11, 1)),
                         'Testing 01-11-26')

    def test_render_yyyy(self):
        self.assertEqual(cfg.render('{yyyy}/{mm}/{dd}', date(2026, 11, 1)),
                         '2026/11/01')

    def test_match_date(self):
        self.assertEqual(cfg.match_date('Testing {dd}-{mm}-{yy}', 'Testing 01-11-26'),
                         date(2026, 11, 1))

    def test_match_date_rejects_the_legacy_dots(self):
        self.assertIsNone(cfg.match_date('Testing {dd}-{mm}-{yy}', 'Testing 02.11.26'))

    def test_match_date_rejects_an_impossible_day(self):
        self.assertIsNone(cfg.match_date('Testing {dd}-{mm}-{yy}', 'Testing 31-02-26'))

    def test_testing_date_tries_title_then_branch(self):
        block = dict(cfg.DEFAULTS)
        self.assertEqual(
            cfg.testing_date('Testing 03-11-26', 'feature/testing-03-11-26', block),
            date(2026, 11, 3))
        self.assertEqual(
            cfg.testing_date('whatever', 'feature/testing-03-11-26', block),
            date(2026, 11, 3))
        self.assertIsNone(cfg.testing_date('Testing 02.11.26', 'testing/x', block))


class TestBranchPrefix(ConfigCase):
    def test_an_unknown_prefix_is_refused(self):
        self.write({'bratishka': {'delegate': {'branchPrefix': 'topic'}}})
        with self.assertRaises(cfg.ConfigError) as ctx:
            cfg.load(self.repo.name)
        self.assertEqual(ctx.exception.kind, 'invalid_config')

    def test_the_documented_prefixes_are_accepted(self):
        for value in ('', 'auto', 'feature', 'bugfix'):
            self.write({'bratishka': {'delegate': {'branchPrefix': value}}})
            self.assertEqual(cfg.load(self.repo.name)['delegate']['branchPrefix'], value)
