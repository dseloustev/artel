"""`artel-dartdoc` is one contract in five places that must agree.

The skill routes and dispatches, the agent carries the writer's role, `docs/dartdoc.md` holds the
normative rules, the config keys are documented, and the fixtures pin the three rules a later edit
could silently lose. Prose is not asserted on; only the spellings and the shape.
"""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKILL_DIR = 'skills/artel-dartdoc'
SKILL = f'{SKILL_DIR}/SKILL.md'
AGENT = 'agents/artel-dartdoc-writer.md'
CONTRACT = 'docs/dartdoc.md'
CONFIG = 'docs/config.md'
REFERENCE = 'docs/skills-reference.md'
ROUTER = 'skills/artel-using-artel/SKILL.md'
AGENTS = 'docs/agents.md'
FIXTURES = 'tests/fixtures/dartdoc'
CHANGELOG = 'CHANGELOG.md'

KEYS = ('docs.dartdoc.enabled', 'docs.dartdoc.paths', 'docs.dartdoc.analyzeCommand',
        'docs.dartdoc.docCommand', 'docs.dartdoc.requireOnPublicDeclarations')
FIELDS = ('Purpose', 'Invocation', 'Reads', 'Writes', 'Pauses', 'Notes')


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def flat(text):
    return ' '.join(text.split())


def frontmatter(text):
    return text.split('---', 2)[1]


class TestSkill(unittest.TestCase):

    def setUp(self):
        self.text = read(SKILL)

    def test_the_folder_and_the_name_agree(self):
        self.assertEqual('name: artel-dartdoc', frontmatter(self.text).strip().splitlines()[0])

    def test_the_description_is_auto_invocable_and_carries_a_negative_clause(self):
        description = re.search(r'^description:\s*"(.+)"$', frontmatter(self.text),
                                re.MULTILINE).group(1)
        self.assertLessEqual(len(description), 1024)
        self.assertNotIn('MANUAL ONLY', description)
        self.assertIn('Never', description)
        self.assertIn('Dart', description)
        self.assertNotIn('autoinvoke', self.text)
        self.assertNotIn('disable-model-invocation', self.text)

    def test_it_declares_no_model_and_no_claude_switch(self):
        self.assertNotIn('\nmodel:', self.text)
        self.assertNotIn('claude', self.text.lower())

    def test_it_is_an_orchestrator_over_the_writer(self):
        self.assertIn('artel-dartdoc-writer', self.text)
        self.assertIn('the `subagent` tool', self.text)
        self.assertIn('${ARTEL_ROOT}/docs/dartdoc.md', self.text)

    def test_it_resolves_the_model_site_and_the_fallback(self):
        self.assertIn('`agents.dartdoc`', self.text)
        self.assertIn('`planner.default`', self.text)

    def test_it_carries_the_three_modes(self):
        for mode in ('`new`', '`audit`', '`migrate`'):
            with self.subTest(mode):
                self.assertIn(mode, self.text)

    def test_it_carries_the_three_operational_sections(self):
        for heading in ('## Prerequisites', '## Hard rules', '## Common mistakes'):
            with self.subTest(heading):
                self.assertIn(heading, self.text)

    def test_it_attributes_the_adapted_skill(self):
        self.assertIn('Adapted from ai-plugins plugins/flutter (writing-dartdoc, v0.3.0).',
                      self.text)

    def test_it_does_not_link_into_ai_plugins(self):
        for text in (self.text, read(AGENT), read(CONTRACT)):
            self.assertNotIn('~/.config/opencode/skills/', text)
            self.assertNotIn('wallet-', text)


class TestContract(unittest.TestCase):

    def setUp(self):
        self.text = flat(read(CONTRACT))

    def test_it_names_the_property_as_one_unit(self):
        self.assertIn('A getter and its setter are **one** documentation unit', self.text)
        self.assertIn('A setter is documented directly only when no getter exists', self.text)
        self.assertIn("A setter's parameter is not in the getter's documentation scope",
                      self.text)

    def test_it_proves_a_src_path_is_not_private(self):
        self.assertIn('A `src/` path alone proves nothing about privacy', self.text)
        self.assertIn('re-exports from `src/`', self.text)

    def test_it_carries_the_evidence_order(self):
        for phrase in ('Code establishes mechanics', 'Requirements establish intent',
                       'A name or an old comment establishes nothing',
                       'a forwarding `clear` does not prove server-side deletion'):
            with self.subTest(phrase[:30]):
                self.assertIn(phrase, self.text)

    def test_it_carries_the_writing_order(self):
        for phrase in ('Summary', 'Contract', 'Effects', 'Failures', 'Example'):
            with self.subTest(phrase):
                self.assertIn(phrase, self.text)

    def test_it_carries_the_directive_rules(self):
        for phrase in ('{@template}', '{@macro}', '@nodoc'):
            with self.subTest(phrase):
                self.assertIn(phrase, self.text)
        self.assertIn('a missing comment is a coverage gap, never a reason to hide a declaration',
                      self.text)

    def test_it_validates_from_configuration(self):
        self.assertIn('fvm dart analyze --fatal-warnings --fatal-infos', self.text)
        self.assertIn('fvm dart doc --validate-links', self.text)
        self.assertIn('`verify.fast`', self.text)
        self.assertIn('reported **blocked**, never passed', self.text)

    def test_it_carries_the_report_fields(self):
        for field in ('Scope', 'Coverage', 'Questions', 'Validation', 'Behaviour changes'):
            with self.subTest(field):
                self.assertIn('**{}**'.format(field), self.text)

    def test_it_keeps_docs_update_out_of_api_comments(self):
        self.assertIn('**not** widened to cover API comments', self.text)


class TestAgent(unittest.TestCase):

    def setUp(self):
        self.text = read(AGENT)

    def test_it_is_a_subagent_with_a_description(self):
        head = frontmatter(self.text)
        self.assertIn('mode: subagent', head)
        self.assertIn('description:', head)
        self.assertNotIn('\nmodel:', self.text)

    def test_it_reads_the_contract(self):
        self.assertIn('${ARTEL_ROOT}/docs/dartdoc.md', self.text)

    def test_it_writes_comments_only(self):
        self.assertIn('Signatures, behaviour, exports and lint configuration stay', self.text)


class TestConfig(unittest.TestCase):

    def test_the_key_reference_names_every_key(self):
        text = read(CONFIG)
        for key in KEYS:
            with self.subTest(key):
                self.assertIn(key, text)

    def test_the_default_config_carries_the_documented_defaults(self):
        text = read(CONFIG)
        start = text.index('## The default config')
        block = json.loads(text[start:].split('```json', 1)[1].split('```', 1)[0])
        dartdoc = block['docs']['dartdoc']
        self.assertFalse(dartdoc['enabled'])
        self.assertEqual(dartdoc['paths'], [])
        self.assertEqual(dartdoc['analyzeCommand'],
                         'fvm dart analyze --fatal-warnings --fatal-infos')
        self.assertEqual(dartdoc['docCommand'], 'fvm dart doc --validate-links')
        self.assertFalse(dartdoc['requireOnPublicDeclarations'])


class TestIntegration(unittest.TestCase):

    def test_the_reference_has_a_full_entry(self):
        entry = read(REFERENCE).split('### dartdoc')[1].split('\n### ')[0]
        for field in FIELDS:
            with self.subTest(field):
                self.assertIn('- **{}:**'.format(field), entry)
        self.assertIn('/artel-dartdoc [paths]', entry)
        self.assertIn('dartdoc.md', entry)

    def test_the_router_names_the_route(self):
        self.assertIn('/artel-dartdoc', read(ROUTER))

    def test_the_agent_site_is_documented(self):
        text = flat(read(AGENTS))
        self.assertIn('`dartdoc-writer`', text)
        self.assertIn('`agents.dartdoc`', text)
        self.assertIn('`planner.default`', text)

    def test_the_changelog_names_the_new_skill(self):
        self.assertIn('artel-dartdoc', read(CHANGELOG))


class TestContentFixtures(unittest.TestCase):
    """The three rules a later edit could silently lose, each with its observable result."""

    def test_every_fixture_and_its_expectation_exists(self):
        for name in ('property.dart', 'macro.dart', 'reexport_src.dart', 'reexport_entry.dart',
                     'EXPECTED.md'):
            with self.subTest(name):
                self.assertTrue((ROOT / FIXTURES / name).is_file(), name)

    def test_the_property_fixture_splits_no_contract(self):
        text = read(FIXTURES + '/property.dart')
        self.assertIn('int get value', text)
        self.assertIn('set value(int value)', text)
        self.assertEqual(1, text.count('/// The maximum number of results'))
        self.assertNotIn('/// ', text.split('set value', 1)[1].split('{', 1)[0])

    def test_the_macro_fixture_carries_an_unresolved_macro(self):
        text = read(FIXTURES + '/macro.dart')
        self.assertIn('{@macro transport_batch_envelope}', text)
        self.assertNotIn('{@template transport_batch_envelope}', text)

    def test_the_reexport_fixture_proves_src_is_not_private(self):
        self.assertIn("export 'src/transport_batch.dart' show sendBatch",
                      read(FIXTURES + '/reexport_entry.dart'))

    def test_the_expectations_name_each_rule(self):
        text = flat(read(FIXTURES + '/EXPECTED.md'))
        for phrase in ('counts `BatchLimit.value` **once**',
                       'replaces it with a verified ordinary description',
                       'it is public API and belongs in the inventory'):
            with self.subTest(phrase[:30]):
                self.assertIn(phrase, text)


if __name__ == '__main__':
    unittest.main()
