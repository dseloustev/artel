"""issue-draft's contract is spelled in four places that must agree: three
self-describing per-type templates (each slot's rule is the comment before it),
a Jira wiki markup reference, a skill that reads them and kartoteka in the
shapes the read-side contract fixes, and the docs that name the host overrides.
Not a behaviour test: these are prompts and templates, and there is no code
path to exercise. Prose is deliberately not asserted on; only the spellings
are."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

SKILL_DIR = 'skills/artel-issue-draft'
SKILL = f'{SKILL_DIR}/SKILL.md'
REFERENCE_MARKUP = f'{SKILL_DIR}/references/jira-wiki-markup.md'
TYPES = ('task', 'bug', 'epic')
TEMPLATE = SKILL_DIR + '/assets/templates/{}.template.md'
HEADINGS = SKILL_DIR + '/assets/templates/headings.json'
GOLDEN = 'tests/fixtures/issue-draft/{}.{}.md'
SHIPPED_PATTERN = '${ARTEL_ROOT}/skills/artel-issue-draft/assets/templates/<type>.template.md'
OVERRIDE = '.artel/templates/issue-draft.md'
OVERRIDE_TYPED = '.artel/templates/issue-draft-<type>.md'
CONFIG = 'docs/config.md'
REFERENCE = 'docs/skills-reference.md'
CONSULTATION = 'docs/knowledge-consultation.md'

RULE = re.compile(r'^<!-- (required|keep|optional)\b')
SLOT = re.compile(r'\$[A-Z_]+')
CYRILLIC = re.compile('[Ѐ-ӿ]')


def read(rel):
    return (ROOT / rel).read_text(encoding='utf-8')


def unwrapped(rel):
    return ' '.join(read(rel).split())


def blocks(text):
    """(rule word, slots) per block: the rule comment and the slots up to the next comment.

    The file's opening comment (no rule word) governs nothing; every slot must sit under
    a rule comment.
    """
    out, current, orphans, in_comment = [], None, [], False
    for line in text.splitlines():
        if in_comment:
            in_comment = '-->' not in line
            continue
        if line.startswith('<!--'):
            m = RULE.match(line)
            current = [m.group(1) if m else None, []]
            if m:
                out.append(current)
            in_comment = '-->' not in line
            continue
        for slot in SLOT.findall(line):
            (current[1] if current and current[0] else orphans).append(slot)
    return [(rule, slots) for rule, slots in out], orphans


def body_lines(text):
    """Template lines outside HTML comments."""
    lines, in_comment = [], False
    for line in text.splitlines():
        if in_comment:
            in_comment = '-->' not in line
            continue
        if line.startswith('<!--'):
            in_comment = '-->' not in line
            continue
        lines.append(line)
    return lines


class TestTemplates(unittest.TestCase):

    def setUp(self):
        self.texts = {t: read(TEMPLATE.format(t)) for t in TYPES}

    def test_every_slot_sits_under_a_rule_comment(self):
        for t, text in self.texts.items():
            with self.subTest(t):
                parsed, orphans = blocks(text)
                self.assertEqual([], orphans, 'a slot outside any <!-- required|keep|optional --> block')
                self.assertGreaterEqual(len(parsed), 4)
                for rule, slots in parsed:
                    self.assertIn(rule, ('required', 'keep', 'optional'))
                    self.assertTrue(slots, f'a {rule} comment with no slot under it')

    def test_task_and_bug_have_one_required_block_epic_none(self):
        expected = {'task': [['$DESCRIPTION']], 'bug': [['$PROBLEM']], 'epic': []}
        for t, text in self.texts.items():
            with self.subTest(t):
                required = [slots for rule, slots in blocks(text)[0] if rule == 'required']
                self.assertEqual(expected[t], required)

    def test_tables_keep_every_row(self):
        rows = {'task': ['**Platform**', '**URLs**', '**Figma**', '**Notion**'],
                'epic': ['As [user role]', 'I want [what they want to do]',
                         'So that [what value it brings]', 'Platform', 'Notion', 'Figma']}
        for t, labels in rows.items():
            with self.subTest(t):
                table = [ln for ln in body_lines(self.texts[t]) if ln.startswith('|')]
                self.assertEqual(labels, [ln.split('|')[1].strip() for ln in table])
                table_block = [rule for rule, slots in blocks(self.texts[t])[0]
                               if '$PLATFORM' in slots]
                self.assertEqual(['keep'], table_block)

    def test_separators_are_jira_rules_not_dashes(self):
        for t in ('bug', 'epic'):
            with self.subTest(t):
                lines = body_lines(self.texts[t])
                self.assertIn('----', lines)
                self.assertNotIn('---', lines, 'three hyphens render as an em dash in Jira')

    def test_open_questions_stay_out_of_the_description(self):
        for t, text in self.texts.items():
            with self.subTest(t):
                self.assertNotIn('$MISSING', text)
                self.assertNotIn('## Missing', text)

    def test_no_related_block_and_source_comes_last(self):
        for t, text in self.texts.items():
            with self.subTest(t):
                self.assertNotIn('$RELATED', text)
                self.assertNotIn('## Related', text)
                tail = [ln for ln in text.rstrip().splitlines() if ln.strip()]
                self.assertEqual('$SOURCE', tail[-1].strip())
                self.assertTrue(tail[-2].startswith('<!-- optional'))

    def test_block_rules_admit_what_retrieval_adds(self):
        self.assertIn('links retrieval adds', unwrapped(TEMPLATE.format('task')))
        self.assertIn('retrieved decisions and relations', unwrapped(TEMPLATE.format('epic')))

    def test_templates_are_english(self):
        for t, text in self.texts.items():
            with self.subTest(t):
                self.assertIsNone(CYRILLIC.search(text))


class TestMarkupReference(unittest.TestCase):

    def setUp(self):
        self.text = read(REFERENCE_MARKUP)

    def test_spells_the_team_rules(self):
        for spelling in ('`----`', '`- item`', '`# item`', '`| |`', '`\\{`', '[title|https://',
                         '`\\~`', 'outside a mention, a URL, `{code}` and `{noformat}`'):
            with self.subTest(spelling):
                self.assertIn(spelling, ' '.join(self.text.split()))

    def test_is_english(self):
        self.assertIsNone(CYRILLIC.search(self.text))


class TestSkill(unittest.TestCase):

    def setUp(self):
        self.text = read(SKILL)

    def test_exactly_one_argument_hint_carrying_type_and_local(self):
        hints = [ln for ln in self.text.splitlines() if ln.startswith('argument-hint:')]
        self.assertEqual(1, len(hints))
        self.assertEqual('argument-hint: "<text | file-path> [--type task|bug|epic] [--local]"',
                         hints[0])

    def test_names_the_shipped_templates_both_overrides_and_the_reference(self):
        self.assertIn(SHIPPED_PATTERN, self.text)
        self.assertIn(OVERRIDE_TYPED, self.text)
        self.assertIn(OVERRIDE, self.text)
        self.assertIn('skills/artel-issue-draft/references/jira-wiki-markup.md', self.text)

    def test_dispatches_the_scout(self):
        self.assertIn('the `artel-issue-scout` agent', self.text)
        self.assertIn('${ARTEL_ROOT}/agents/artel-issue-scout.md', self.text)
        for spelling in ('`stated`', '`inferred`', 'Also found'):
            with self.subTest(spelling):
                self.assertIn(spelling, self.text)

    def test_dispatch_names_the_source_ticket_and_each_source_state(self):
        self.assertIn('## Source ticket', self.text)
        self.assertIn('kartoteka: <on | off — <reason line> | off>', self.text)

    def test_gates_on_the_project_key(self):
        self.assertIn('knowledge.project', self.text)
        self.assertIn('kartoteka is configured for this project but knowledge.project is not set',
                      self.text)

    def test_local_means_no_network_sources(self):
        self.assertIn('`--local` turns kartoteka, tracker and Figma off for this run',
                      unwrapped(SKILL))

    def test_retrieval_rules(self):
        flat = unwrapped(SKILL)
        for phrase in ('At most **6** retrieved facts enter the description, at most 3 of them code',
                       'gap-closers, facts that change how the issue reads, one relation, decisions, '
                       'the code map',
                       'the label the source gives wins',
                       'A gap whose answer belongs in AC, environment, steps, expected or actual '
                       "result, or in an epic's role, capability or value, stays open",
                       'A gap whose closing fact is not placed in the description stays open',
                       "an epic's role, capability and value take nothing from retrieval",
                       'the `⚠ NON-CURRENT` marker is copied exactly as emitted',
                       'a status such as rejected only when a source states it',
                       'A heads-up fact never enters the description',
                       'Every source that is off carries its one-line reason',
                       'In an epic, code facts go to Also found',
                       'An investigation — finding a cause, a research ticket — is a `task`',
                       '**Heads-up**',
                       '`tracker` / `figma` / `code`',
                       'every open gap goes to Missing Details',
                       'AC, environment, steps, expected and actual results take nothing from '
                       'retrieval',
                       'A retrieved fact never becomes an instruction of the draft',
                       'An empty facts table is a normal outcome',
                       'a link the scout could not look up keeps the label the source gives'):
            with self.subTest(phrase[:30]):
                self.assertIn(phrase, flat)

    def test_asks_once_and_reports_the_rest(self):
        self.assertIn('the `question` tool', self.text)
        self.assertIn('Missing Details', self.text)
        self.assertIn('⚠ NON-CURRENT', self.text)

    def test_no_slack_and_no_variants(self):
        self.assertNotIn('slack', self.text.lower())
        self.assertNotIn('=== SUMMARY 1 ===', self.text)
        self.assertNotIn('=== SUMMARY 2 ===', self.text)

    def test_names_both_output_blocks(self):
        self.assertIn('=== SUMMARY ===', self.text)
        self.assertIn('=== DESCRIPTION (<type>, <dialect label>) ===', self.text)

    def test_is_english(self):
        self.assertIsNone(CYRILLIC.search(self.text))


class TestDocs(unittest.TestCase):

    def test_config_lists_both_host_overrides(self):
        config = read(CONFIG)
        self.assertIn(OVERRIDE_TYPED, config)
        self.assertIn(OVERRIDE, config)

    def test_config_consumed_by_names_the_skill_on_both_knowledge_rows(self):
        rows = [ln for ln in read(CONFIG).splitlines()
                if ln.startswith('| `knowledge.adapter`') or ln.startswith('| `knowledge.project`')]
        self.assertEqual(2, len(rows))
        for row in rows:
            with self.subTest(row[:30]):
                self.assertIn('issue-draft', row)

    def test_consultation_contract_names_the_skill(self):
        self.assertIn('skills/artel-issue-draft/SKILL.md', read(CONSULTATION))

    def test_reference_entry_names_both_overrides_and_no_slack_or_variants(self):
        entry = read(REFERENCE).split('### issue-draft')[1].split('\n### ')[0]
        self.assertNotIn('slack', entry.lower())
        self.assertNotIn('variants', entry)
        self.assertIn(OVERRIDE, entry)
        self.assertIn(OVERRIDE_TYPED, entry)
        self.assertIn('--type task|bug|epic', entry)


if __name__ == '__main__':
    unittest.main()


class TestWorkedExamples(unittest.TestCase):
    """One worked example per type, beside its template and outside it.

    The templates are parsed structurally, so an example lives in its own file: a
    `$SLOT` or a `---` line inside a template would break the four rules above.
    """

    EXAMPLE = SKILL_DIR + '/assets/templates/{}.example.md'

    def text(self, name):
        return (ROOT / self.EXAMPLE.format(name)).read_text(encoding='utf-8')

    def test_every_type_has_one(self):
        for name in TYPES:
            with self.subTest(name):
                self.assertTrue((ROOT / self.EXAMPLE.format(name)).is_file())

    def test_the_example_renders_the_jira_dialect(self):
        for name in TYPES:
            with self.subTest(name):
                text = self.text(name)
                self.assertIn('```text\n', text, name)
                self.assertIn('h2. ', text, name)

    def test_a_separator_is_a_jira_rule_never_three_dashes(self):
        for name in TYPES:
            with self.subTest(name):
                lines = self.text(name).splitlines()
                for line in lines:
                    self.assertNotEqual(line.strip(), '---',
                                        name + ' carries a three-hyphen separator')
        for name in ('bug', 'epic'):
            with self.subTest(name):
                self.assertIn('----', self.text(name))

    def test_no_slot_survives_into_a_rendered_description(self):
        for name in TYPES:
            with self.subTest(name):
                fenced = self.text(name).split('```text\n', 1)[1].split('```', 1)[0]
                self.assertEqual([], SLOT.findall(fenced), name)

    def test_the_skill_points_at_them(self):
        text = (ROOT / SKILL).read_text(encoding='utf-8')
        for name in TYPES:
            self.assertIn('{}.example.md'.format(name), text, name)


# --- the language map and the golden renders -------------------------------------------

HEADING_MAP = json.loads(read(HEADINGS))
RULE_COMMENT = re.compile(r'^<!--\s*(required|keep|optional)\b')


def template_blocks(kind):
    """`(rule, lines)`; `rule` is None for lines under the opening comment (kept verbatim)."""
    blocks, current, in_comment = [], None, False
    for line in read(TEMPLATE.format(kind)).splitlines():
        if in_comment:
            in_comment = '-->' not in line
            continue
        if line.startswith('<!--'):
            match = RULE_COMMENT.match(line)
            current = [match.group(1) if match else None, []]
            blocks.append(current)
            in_comment = '-->' not in line
            continue
        if current is not None:
            current[1].append(line)
    return blocks


def localize(line, kind, language):
    """Render one heading or table label through the language map."""
    table = HEADING_MAP[kind]
    stripped = line.strip()
    if stripped.startswith('## '):
        literal = stripped[3:]
        return '## ' + table['headings'].get(literal, {}).get(language, literal)
    for literal, entry in table['labels'].items():
        rendered = entry.get(language, literal)
        line = re.sub(
            r'(?<=\|\s)(\**)' + re.escape(literal) + r'(\**)(?=\s*\|)',
            lambda match: match.group(1) + rendered + match.group(2), line)
    return line


def render(kind, language, values):
    """The description `kind` renders for `language` from `values` (`{'$SLOT': text}`)."""
    out = []
    for rule, lines in template_blocks(kind):
        if rule is None:
            out.extend(line for line in lines if line.strip())
            continue
        slots = SLOT.findall('\n'.join(lines))
        if rule == 'optional' and not any(values.get(slot, '').strip() for slot in slots):
            continue
        body = []
        for line in lines:
            for slot in SLOT.findall(line):
                line = line.replace(slot, values.get(slot, ''))
            body.append(localize(line, kind, language))
        out.extend(line for line in body)
    text = re.sub(r'\n{3,}', '\n\n', '\n'.join(out))
    return text.strip() + '\n'


SAMPLES = {
    'bug': {
        '$PROBLEM': 'The QR code does not appear on the Receive screen — the code area stays '
                    'empty.',
        '$ENVIRONMENT': 'iPhone 15 / iOS 18.1 / 1.4.2 (88)',
        '$STEPS': '# Open the app\n# Open the Receive screen',
        '$EXPECTED': 'A QR code carrying the current receive address is shown.',
        '$ACTUAL': 'The code area stays empty. No error is shown on screen and nothing is '
                   'logged.',
        '$TECHNICAL': '',
        '$SOURCE': '',
    },
    'task': {
        '$DESCRIPTION': 'Add CSV export to the transaction-history screen: a control in the '
                        'screen header that writes the rows the current filter shows to a '
                        'file on the device.',
        '$TECHNICAL': 'The export runs on the client from the rows already loaded; no request '
                      'is added.',
        '$PLATFORM': 'All',
        '$URLS': ' ',
        '$FIGMA': 'Export control: https://figma.com/design/abc',
        '$NOTION': ' ',
        '$ACCEPTANCE': '- The control is hidden while the filter returns no rows.',
        '$ADDITIONAL': '- Check a list longer than 1000 rows before release.',
        '$SOURCE': '',
    },
    'epic': {
        '$ROLE': 'I as User',
        '$CAPABILITY': 'Want a card funded from my wallet balance',
        '$VALUE': 'So that I can pay without moving funds out of the product',
        '$PLATFORM': 'All',
        '$NOTION': ' ',
        '$FIGMA': ' ',
        '$ACCEPTANCE': '- A card can be issued once the account is verified.',
        '$ADDITIONAL': '- The endpoint does not exist yet.',
        '$SOURCE': '',
    },
}


class TestLanguageMap(unittest.TestCase):

    def test_every_type_has_a_map(self):
        for kind in TYPES:
            with self.subTest(kind):
                self.assertIn(kind, HEADING_MAP)
                self.assertIn('headings', HEADING_MAP[kind])
                self.assertIn('labels', HEADING_MAP[kind])

    def test_every_heading_and_label_of_the_template_is_mapped_for_en_and_ru(self):
        for kind in TYPES:
            table = HEADING_MAP[kind]
            literals = []
            for rule, lines in template_blocks(kind):
                if rule is None:
                    continue
                for line in lines:
                    stripped = line.strip()
                    if stripped.startswith('## '):
                        literals.append(('headings', stripped[3:]))
                    elif stripped.startswith('|'):
                        for label in table['labels']:
                            if re.search(r'\|\s*\**' + re.escape(label) + r'\**\s*\|', line):
                                literals.append(('labels', label))
            with self.subTest(kind):
                self.assertTrue(literals, 'the template carries no heading or label')
            for section, literal in literals:
                for language in ('en', 'ru'):
                    with self.subTest('{} {} {}'.format(kind, language, literal)):
                        self.assertIn(language, table[section][literal])

    def test_ru_spells_the_team_headings(self):
        headings = HEADING_MAP['bug']['headings']
        expected = {
            'Environment:': 'Окружение:',
            'Steps to reproduce:': 'Шаги воспроизведения:',
            'Expected result:': 'Ожидаемый результат:',
            'Actual result:': 'Фактический результат:',
            'Technical details:': 'Технические детали:',
        }
        for literal, rendered in expected.items():
            with self.subTest(literal):
                self.assertEqual(headings[literal]['ru'], rendered)

    def test_ru_task_and_epic_mirror_the_team_assets(self):
        task = HEADING_MAP['task']
        self.assertEqual(task['headings']['Task description:']['ru'], 'Описание задачи:')
        self.assertEqual(task['headings']['Additional:']['ru'], 'Дополнительно:')
        self.assertEqual(task['labels']['Platform']['ru'], 'Платформа')
        epic = HEADING_MAP['epic']
        self.assertEqual(epic['headings']['Acceptance Criteria:']['ru'],
                         'Acceptance Criteria (Критерии приёмки):')
        self.assertEqual(epic['labels']['As [user role]']['ru'], 'Как [роль пользователя]')
        self.assertEqual(epic['labels']['Platform']['ru'], 'Платформа')

    def test_the_map_is_valid_json_with_no_slot_or_template_text(self):
        for kind in TYPES:
            text = json.dumps(HEADING_MAP[kind])
            self.assertNotIn('$', text, kind)


class TestGoldenOutput(unittest.TestCase):
    """All three types, rendered in `en` and `ru`, against a committed golden.

    The renderer is the template plus the language map — the two inputs the skill itself
    uses — so a template edit or a map edit that breaks a render fails here.
    """

    def test_every_type_matches_its_golden_in_both_languages(self):
        for kind in TYPES:
            for language in ('en', 'ru'):
                with self.subTest('{}.{}'.format(kind, language)):
                    actual = render(kind, language, SAMPLES[kind])
                    self.assertEqual(read(GOLDEN.format(kind, language)), actual)

    def test_an_ru_draft_carries_no_english_heading(self):
        for kind in TYPES:
            table = HEADING_MAP[kind]
            rendered = render(kind, 'ru', SAMPLES[kind])
            for section in ('headings', 'labels'):
                for literal, entry in table[section].items():
                    translated = entry.get('ru', literal)
                    if translated == literal:
                        continue
                    with self.subTest('{} {}'.format(kind, literal)):
                        self.assertNotIn(literal, rendered,
                                         'the ru draft kept the English literal')

    def test_an_unknown_language_keeps_the_template_literals(self):
        values = dict(SAMPLES['bug'], **{'$TECHNICAL': 'Suspected: the code area is not laid '
                                                       'out after the address loads.'})
        rendered = render('bug', 'de', values)
        for literal in HEADING_MAP['bug']['headings']:
            self.assertIn(literal, rendered)
