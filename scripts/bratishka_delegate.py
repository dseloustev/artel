"""bratishka-delegate: the batch grammar behind delegating tickets to the bot.

The engine holds no tracker client: the tracker is reached only through the host's
MCP tools, which only a skill can call. So the skill gathers the facts
(`jira_get_issue`, `jira_get_transitions`) and this module decides from them --
which key is usable, which status move each one needs, what prompt each task
gets, and what the report says. One task, one branch and one pull request per
issue, all of them independent.

Every requested key ends in exactly one outcome (`OUTCOMES`), so a key can never
be dropped silently and one bad key never cancels a batch.

Pure library: no CLI, no network, no config loading, no third-party imports.

Contract: docs/bratishka-duty.md (`## Delegating a ticket`), docs/tracker-status.md
(the status resolution), docs/config.md (`bratishka.delegate`).
"""
import re

import bratishka_testing
import pr_title

# The outcome vocabulary; the report renders one row per requested key.
OUTCOMES = ('ready', 'invalid', 'needs-decision', 'blocked', 'rejected',
            'spawn-failed', 'failed', 'completed')
# The two moves one issue needs, in order.
INTENTS = ('start', 'handoff')
# A transition whose name reads like a move backwards needs confirming.
ROLLBACK_RE = re.compile(r'^(back|reopen|return|revert)\b', re.IGNORECASE)
ROLLBACK_WORDS = ('вернуть', 'назад', 'открыть заново')

# The one branch scheme: `<prefix>/<KEY>-<slug>[-v<N>]` -- docs/bratishka-duty.md.
BRANCH_RE = re.compile(
    r'^(?:(?P<prefix>feature|bugfix)/)?'
    r'(?P<key>[A-Z]+-\d+)-'
    r'(?P<slug>[a-z0-9]+(?:-[a-z0-9]+)*)$')
TAIL_RE = re.compile(r'^(?P<key>[A-Z]+-\d+)-(?P<rest>.+)$')
ATTEMPT_RE = re.compile(r'^v(?P<number>[2-9]|[1-9][0-9]+)$')
VERSION_RE = re.compile(r'^v\d+$')
# The 8-hex task marker the bot appends to a branch it cannot rename away.
MARKER_RE = re.compile(r'^[0-9a-f]{8}$')
# An issue type that names a defect takes the `bugfix` prefix.
DEFECT_RE = re.compile(r'^(bug|defect|error)', re.IGNORECASE)
DEFECT_WORDS = ('ошибка', 'дефект')

# The alias lists of docs/tracker-status.md, in that file's precedence order.
INTENT_ALIASES = {
    'start': ('in progress', 'in development', 'in work', 'doing', 'start progress',
              'start work', 'в работе', 'в процессе', 'в разработке', 'начато',
              'выполняется'),
    'handoff': ('code review', 'in review', 'ready for review', 'ready for code review',
                'review', 'pr review', 'на ревью', 'на код-ревью', 'код-ревью', 'ревью',
                'на проверке', 'на рассмотрении'),
    # The hand-back intent (bratishka_return): the queue status a task a human
    # must do goes back to. It is not in INTENTS, so a delegated batch never
    # resolves a third move. Anything naming a review status is left out on
    # purpose -- a whole-word match on `review` would make it one.
    'return': ('to do', 'todo', 'to-do', 'backlog', 'new', 'open',
               'к выполнению', 'в очередь', 'новая', 'новое', 'открыть'),
}

# A delegated task's prompt: self-contained, because the spawned session cannot
# see the chat. Placeholders are filled through `bratishka_testing.render_override`.
PROMPT_TEMPLATE = '''\
Implement ticket {key}: {summary}.

Context
- Repository: {repo}, base branch {base_ref}.
- Ticket: {url}

Description (verbatim from the tracker)
{description}
{acceptance_block}
Constraints
- Fix the root cause, not the symptom: trace the reported problem to the defect and fix it
  at its origin. A guard, a retry or a UI patch that hides the symptom is not a fix. When the
  root cause cannot be fixed in this change, describe it in the pull request with the
  evidence, the reason it cannot be fixed here, and the follow-up; label the shipped change a
  mitigation.
- Create the branch `{branch}` and open the pull request with the title `{title}`. Open it as a
  draft while you work and mark it ready for review when the work is complete.
{rule_lines}{branch_rule}- Fill the pull-request description from the repository's own template, in {language}: keep its
  headings, order and checklists, and replace every placeholder with real content.
{reviewer_line}- Write commit messages that include `{key}` and never contain `#` (no issue links such as `#123`).
- Never leave `FIXME` comments: resolve them before pushing or describe the deferred work in the
  pull request and ticket.
- Do not put anyone in the assignees — not on the pull request and not on the ticket.
- Follow the repository's `AGENTS.md` and its documented conventions.
- Keep the change scoped to this ticket; no drive-by refactors.
- Run the repository's documented verification commands before pushing.
- Do not wait for CI after opening the pull request.

If anything in the ticket is ambiguous, pick the most reasonable reading, implement it, and state
the assumption in the pull-request description. Do not stop to ask questions.
'''

# The scheme bullet a prompt carries; `{scheme}` is the row's own prefix, or none.
BRANCH_RULE = '''\
- The branch must match `{scheme}` exactly: 2-5 lowercase English words in the slug; `-vN` only
  for a later attempt (`N >= 2`, no leading zero). No other suffix -- no task id, hash, timestamp
  or random tail. When the base name is taken by a branch whose pull request is closed or
  cancelled, or by a branch with no pull request, take the next attempt number; never
  force-push, rename or reuse another branch, and when no rule gives a free name, stop and
  report instead of inventing a tail.
'''


def branch_rule(prefix):
    """The scheme bullet for one row: its actual prefix, `''` when the prefix is off."""
    scheme = '{}<KEY>-<slug>[-v<N>]'.format(prefix + '/' if prefix else '')
    return BRANCH_RULE.format(scheme=scheme)


def parse_keys(values):
    """Every key in `values`, deduped, in the order the person gave them."""
    keys = []
    seen = set()
    for value in values or []:
        for token in re.split(r'[\s,;]+', str(value or '')):
            token = token.strip().upper()
            if token and token not in seen:
                seen.add(token)
                keys.append(token)
    return keys


def idempotency_key(key, day=None):
    """`<KEY>:agent`; a date suffix only for a deliberate second run of one key.

    The key is per issue on purpose: `idempotency_key` is active-scoped per API
    client, so one key shared by two issues would collapse them into one task.
    """
    base = '{}:agent'.format(key)
    return '{base}:{day}'.format(base=base, day=day.isoformat()) if day else base


def spawn_check(key, recorded, spawn):
    """`retry`, `new` or `needs-decision` from one `spawn_task` answer.

    `recorded` is the task id this run already holds for `key`, or `''`. A
    `deduplicated: true` answer is a retry of that task and nothing else: a
    spawn carrying another id, or one when nothing was recorded, is a task this
    run did not create and needs a human decision rather than a silent adoption.
    """
    spawn = spawn if isinstance(spawn, dict) else {}
    task_id = str(spawn.get('task_id') or '')
    recorded = str(recorded or '')
    if not spawn.get('deduplicated'):
        return {'key': key, 'outcome': 'new', 'task_id': task_id, 'recorded': recorded,
                'reason': ''}
    if recorded and task_id == recorded:
        return {'key': key, 'outcome': 'retry', 'task_id': task_id, 'recorded': recorded,
                'reason': 'the task this run recorded was reused'}
    return {'key': key, 'outcome': 'needs-decision', 'task_id': task_id, 'recorded': recorded,
            'reason': ('the spawn was deduplicated into task {!r}, which this run did not '
                       'record for this key ({!r})').format(task_id or 'unknown',
                                                            recorded or 'nothing')}


def _norm(text):
    return ' '.join(str(text or '').split()).strip().lower()


def _transition(entry):
    to = entry.get('to')
    target = to.get('name') if isinstance(to, dict) else to
    return {'id': entry.get('id'), 'name': entry.get('name') or '',
            'to': str(target or '')}


def _all(transitions):
    return [_transition(entry) for entry in transitions or [] if isinstance(entry, dict)]


def _word(alias, text):
    """`alias` as a whole word inside `text` (both already normalized)."""
    return re.search(r'(?<![^\W_])' + re.escape(alias) + r'(?![^\W_])', text) is not None


def _stop(reason, candidates=()):
    return {'outcome': 'needs-decision', 'transition_id': None, 'target': '',
            'reason': reason, 'candidates': list(candidates)}


def resolve_status(transitions, intent, override='', current=''):
    """Resolve one move, or say why it stops (docs/tracker-status.md).

    `outcome` is `resolved`, `skip` (the issue is already there), `confirm` (the
    transition reads like a rollback) or `needs-decision` (nothing matched, or
    two statuses did). An override is matched exactly and never falls back to
    the aliases, so a typo stops instead of moving to another status.
    """
    if intent not in INTENT_ALIASES:
        raise ValueError('unknown intent: {!r}'.format(intent))
    found = _all(transitions)
    if override:
        wanted = _norm(override)
        matches = [item for item in found
                   if _norm(item['to']) == wanted or _norm(item['name']) == wanted]
        if not matches:
            return _stop('no available transition reaches {!r}'.format(override), found)
        if len({item['to'] for item in matches}) > 1:
            return _stop('two transitions match {!r}'.format(override), matches)
        return _decide(matches[0], current)

    aliases = INTENT_ALIASES[intent]
    exact = [item for item in found
             if _norm(item['to']) in aliases or _norm(item['name']) in aliases]
    if not exact:
        exact = [item for item in found
                 if any(_word(alias, _norm(item['to'])) or _word(alias, _norm(item['name']))
                        for alias in aliases)]
    targets = {item['to'] for item in exact}
    if len(targets) == 1:
        return _decide(exact[0], current)
    if len(targets) > 1:
        return _stop('several statuses match the {} aliases'.format(intent), exact)
    return _stop('nothing matches the {} aliases'.format(intent), found)


def _decide(transition, current):
    result = {'outcome': 'resolved', 'transition_id': transition['id'],
              'target': transition['to'], 'reason': '', 'candidates': [transition]}
    if current and _norm(transition['to']) == _norm(current):
        result.update(outcome='skip', reason='already in {!r}'.format(transition['to']))
        return result
    name = transition['name']
    if ROLLBACK_RE.match(name.strip()) or any(
            word in _norm(name) for word in ROLLBACK_WORDS):
        result.update(outcome='confirm',
                      reason='the transition {!r} reads like a move backwards'.format(name))
    return result


def _field_text(value):
    """One tracker field as plain text: a string as-is, a rich document flattened.

    A description or custom field may arrive as a string, a list of blocks or an
    Atlassian Document Format object. Only `text` nodes carry words; block nodes
    separate them, so a paragraph never runs into the next one.
    """
    if isinstance(value, str):
        return value.strip()
    parts = []

    def walk(node):
        if isinstance(node, str):
            parts.append(node)
            return
        if isinstance(node, list):
            for child in node:
                walk(child)
            return
        if not isinstance(node, dict):
            return
        if node.get('type') == 'text' and isinstance(node.get('text'), str):
            parts.append(node['text'])
        for child in node.get('content') or []:
            walk(child)
        if node.get('type') in ('paragraph', 'heading', 'listItem', 'codeBlock', 'hardBreak'):
            parts.append('\n')

    walk(value)
    return re.sub(r'\n\s*\n+', '\n', ''.join(parts)).strip()


# A section heading a tracker description may carry its criteria under.
AC_HEADING_RE = re.compile(r'^\s*(?:#{1,6}\s*)?(?:AC|Acceptance criteria)\s*:?\s*$',
                           re.IGNORECASE)
# A bullet or numbered marker, so an AC bullet never keeps its own marker.
BULLET_RE = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+')
# Any other heading, which ends an AC section.
SECTION_RE = re.compile(r'^\s*#{1,6}\s+\S')


def criteria_from_description(description):
    """The bullets under an `## AC` / `## Acceptance criteria` section, or `[]`."""
    collected = []
    inside = False
    for line in str(description or '').splitlines():
        if AC_HEADING_RE.match(line):
            inside = True
            continue
        if not inside:
            continue
        if SECTION_RE.match(line):
            break
        text = BULLET_RE.sub('', line).strip()
        if text:
            collected.append(text)
    return collected


def acceptance_criteria(facts, ac_field=''):
    """The acceptance criteria the prompt carries, or `[]` when the issue states none.

    A configured `delegate.acField` is authoritative: its value is read, never the
    description's own section. With no field configured, the description's `## AC`
    or `## Acceptance criteria` section is used. Nothing is ever invented.
    """
    if ac_field:
        text = facts.get('ac') or ''
        return [BULLET_RE.sub('', line).strip()
                for line in text.splitlines() if line.strip()]
    return criteria_from_description(facts.get('description'))


def _acceptance_block(criteria):
    """The `Acceptance criteria` paragraph `PROMPT_TEMPLATE` fills, or `''`."""
    items = [str(item).strip() for item in criteria or [] if str(item).strip()]
    if not items:
        return ''
    return '\nAcceptance criteria\n{}\n'.format(
        '\n'.join('- {}'.format(item) for item in items))


def _rule_lines(rules):
    """`delegate.promptRules` as constraint bullets, verbatim, one per line."""
    return ''.join('- {}\n'.format(str(rule).strip())
                   for rule in rules or [] if str(rule).strip())


def issue_facts(issue, ac_field=''):
    """`(summary, description, url, current_status, done)` from one issue payload."""
    fields = issue.get('fields') if isinstance(issue, dict) else None
    fields = fields if isinstance(fields, dict) else {}
    status = fields.get('status') if isinstance(fields.get('status'), dict) else {}
    category = status.get('statusCategory') if isinstance(status.get('statusCategory'),
                                                          dict) else {}
    kind = fields.get('issuetype') if isinstance(fields.get('issuetype'), dict) else {}
    done = _norm(category.get('key')) == 'done'
    facts = {
        'summary': str(fields.get('summary') or '').strip(),
        'description': _field_text(fields.get('description')),
        'url': str(issue.get('url') or issue.get('self') or '').strip(),
        'current': str(status.get('name') or '').strip(),
        'type': str(kind.get('name') or '').strip(),
        'done': done,
        'ac': '',
    }
    if ac_field:
        facts['ac'] = _field_text(fields.get(ac_field))
    return facts


def issue_outcome(issue):
    """`ready`, `invalid` or `needs-decision` from one issue payload alone."""
    if not isinstance(issue, dict) or not issue_facts(issue)['summary']:
        return 'invalid'
    return 'needs-decision' if issue_facts(issue)['done'] else 'ready'


def batch_row(key, outcome, **fields):
    """One report row: the outcome plus whatever else is known about the key."""
    row = {'key': key, 'outcome': outcome}
    row.update({name: value for name, value in fields.items() if value is not None})
    return row


def counts(rows):
    """How many rows carry each outcome, for the closing line of a report."""
    result = {}
    for row in rows:
        outcome = row.get('outcome') or 'invalid'
        result[outcome] = result.get(outcome, 0) + 1
    return result


def needs_confirmation(rows, max_batch):
    """Whether the batch is larger than `delegate.maxBatch` ready issues."""
    ready = [row for row in rows if row.get('outcome') == 'ready']
    limit = max_batch if isinstance(max_batch, int) and max_batch > 0 else 5
    return len(ready) > limit


def _reviewer_line(reviewer):
    """The reviewer bullet one prompt carries, or `''` when nobody is configured."""
    if not reviewer:
        return ''
    return ('- Request {} as the reviewer on the pull request. '
            'Re-request their review after later updates.\n'.format(reviewer))


def prompt_values(facts, key, repo, base_ref, branch, title, reviewer, language,
                  branch_rule='', acceptance='', rules=()):
    """The values `PROMPT_TEMPLATE` fills, one dict per issue."""
    return {
        'acceptance_block': acceptance,
        'base_ref': base_ref or 'the repository default',
        'branch': branch,
        'branch_rule': branch_rule,
        'description': facts['description'] or 'Not provided in the tracker.',
        'key': key,
        'language': language or 'en',
        'repo': repo,
        'reviewer_line': _reviewer_line(reviewer),
        'rule_lines': _rule_lines(rules),
        'summary': facts['summary'],
        'title': title,
        'url': facts['url'] or 'not provided',
    }


def compose_prompt(values):
    """The prompt one spawned task receives, with every placeholder filled."""
    return bratishka_testing.render_override(PROMPT_TEMPLATE, values)


def slug(text, limit=5):
    """A short lower-case slug from a ticket summary, never shorter than two words.

    The scheme wants 2-5 words and reads a trailing `-vN` as an attempt number, so a
    short summary is padded and a version-looking or marker-looking last word is
    replaced: a branch the planner writes must always parse as itself, with no
    attempt and no marker tail.
    """
    words = re.findall(r'[a-z0-9]+', _norm(text))[:limit]
    while len(words) < 2:
        words.append('change')
    if VERSION_RE.match(words[-1]) or MARKER_RE.match(words[-1]):
        words[-1] = 'change'
    return '-'.join(words)


def branch_prefix(facts, configured='auto'):
    """The prefix one issue's branch takes: explicit, derived from its type, or none."""
    configured = str(configured or '').strip().strip('/')
    if not configured:
        return ''
    if configured != 'auto':
        return configured
    kind = _norm(facts.get('type'))
    defect = DEFECT_RE.match(kind) is not None or any(word in kind for word in DEFECT_WORDS)
    return 'bugfix' if defect else 'feature'


def title_from_branch(branch):
    """The pull-request title a branch implies: prefix dropped, hyphens to spaces."""
    tail = branch.split('/', 1)[1] if '/' in branch else branch
    match = TAIL_RE.match(tail)
    if match is None:
        return tail.replace('-', ' ')
    return '{} {}'.format(match.group('key'), match.group('rest').replace('-', ' '))


def branch_and_title(key, facts, prefix=''):
    """The branch and pull-request title one issue's task is asked to use."""
    name = '{}-{}'.format(key, slug(facts['summary']))
    branch = '{}/{}'.format(prefix, name) if prefix else name
    return branch, title_from_branch(branch)


def parse_branch(name):
    """`(prefix, key, slug, attempt)` from a branch name, or None when it is invalid.

    `prefix` is `''` when the branch carries none. The attempt number is the
    trailing `-vN` with `N >= 2` and no leading zero; `-v1` and `-v01` are
    invalid, not slug words. An 8-hex tail is the bot's task marker and is
    invalid too. A tail that merely looks like another slug word parses, and
    close-out catches it by comparing the slug with the planned one.
    """
    match = BRANCH_RE.match(str(name or ''))
    if match is None:
        return None
    parts = match.group('slug').split('-')
    attempt = None
    if re.match(r'^v\d+$', parts[-1]):
        number = ATTEMPT_RE.match(parts[-1])
        if number is None:
            return None
        attempt = int(number.group('number'))
        parts = parts[:-1]
    if MARKER_RE.match(parts[-1]):
        return None
    if not 2 <= len(parts) <= 5:
        return None
    return {'prefix': match.group('prefix') or '', 'key': match.group('key'),
            'slug': '-'.join(parts), 'attempt': attempt}


def _branch_gap(pr, expected_branch):
    """`(branch_ok, branch_defect, title_fix)` for one pull request against the plan.

    A branch is not fixable by `continue_task` -- it inherits the branch -- so a
    defect stops the key instead of becoming a gap to send back. A title is
    mechanical, so a wrong one comes back as the value to write with
    `gh pr edit --title`.
    """
    if not expected_branch:
        return True, '', ''
    head = str(pr.get('head') or '')
    if not head:
        return False, 'the pull request head branch is unknown', ''
    found = parse_branch(head)
    wanted = parse_branch(expected_branch)
    if found is None:
        return False, ('the head branch {!r} is not '
                       '<prefix>/<KEY>-<slug>[-v<N>]').format(head), ''
    if wanted is None:
        return False, ('the planned branch {!r} is not '
                       '<prefix>/<KEY>-<slug>[-v<N>]').format(expected_branch), ''
    if (found['prefix'] != wanted['prefix'] or found['key'] != wanted['key']
            or found['slug'] != wanted['slug']):
        return False, 'the head branch {!r} is not the planned {!r}'.format(
            head, expected_branch), ''
    expected_title = title_from_branch(head)
    title = str(pr.get('title') or '')
    if title != expected_title or pr_title.check(title):
        expected_errors = pr_title.check(expected_title)
        return True, '', (expected_title if not expected_errors else '')
    return True, '', ''


# A Markdown heading in a pull-request body or a repository template.
HEADING_RE = re.compile(r'^(#{1,6})\s+(.+?)\s*$', re.MULTILINE)
# A Cyrillic letter, the one detectable mark of a Russian body.
CYRILLIC_RE = re.compile('[Ѐ-ӿ]')


def _headings(text):
    """Every Markdown heading's text, in order, lower-cased and without a trailing colon."""
    return [match.group(2).strip().rstrip(':').strip().lower()
            for match in HEADING_RE.finditer(str(text or ''))]


def _assignees(pr):
    """The logins a pull request carries as assignees."""
    found = []
    for entry in pr.get('assignees') or []:
        if isinstance(entry, dict):
            entry = entry.get('login') or entry.get('name') or ''
        entry = str(entry).strip()
        if entry:
            found.append(entry)
    return found


def _language_gap(body, language):
    """The body's language against `language.pr`, for the languages that can be told apart.

    `ru` must carry Cyrillic and `en` must not; any other configured language is
    not guessed at, so it never produces a gap. An empty body is the empty-body
    gap's business.
    """
    if not body.strip():
        return ''
    has_cyrillic = CYRILLIC_RE.search(body) is not None
    if language == 'ru' and not has_cyrillic:
        return 'the pull-request body is not written in ru'
    if language == 'en' and has_cyrillic:
        return 'the pull-request body is not written in en'
    return ''


def _template_gaps(body, template):
    """The gaps between a pull-request body and the repository's own template."""
    gaps = []
    wanted = _headings(template)
    found = _headings(body)
    missing = []
    index = 0
    for heading in wanted:
        try:
            index = found.index(heading, index) + 1
        except ValueError:
            missing.append(heading)
    if missing:
        gaps.append('the pull-request body does not follow the repository template: '
                    'missing or out of order: {}'.format(', '.join(missing)))
    if '<!--' in template and '<!--' in body:
        gaps.append('the pull-request body still carries an unfilled <!-- --> placeholder')
    return gaps


def closeout(key, task, pr, expect_reviewer='', expected_branch='', template=None,
             language='en'):
    """One finished task's outcome, with the gaps a send-back would fix.

    The pull request is the artifact: a task whose completion gate stayed red
    while its pull request exists is `completed` with the gate as a gap, never a
    failed delegation. `pr` is the normalized pull request, or None.
    `expect_reviewer` is `delegate.reviewerLogin`; empty means no reviewer was
    requested, so a missing one is not a gap. A configured login is checked
    against `pr['reviewers']`, the logins the skill read from the pull request.
    `expected_branch` is the plan's branch: a head outside the scheme, or one
    whose slug differs, makes the outcome `needs-decision` and is never sent
    back. `template` is the repository's pull-request template text, or None
    when the skill found none: with one, the body must keep its headings and
    order and carry no unfilled placeholder; without one, a short body passes
    and `pr_template` is False. `language` is `language.pr`: a body in another
    detectable language is a gap.
    """
    task = task if isinstance(task, dict) else {}
    status = str(task.get('status') or '')
    detail = task.get('result_detail')
    detail = detail if isinstance(detail, dict) else {}
    template_text = template if isinstance(template, str) else ''
    gaps = []
    branch_ok, branch_defect, title_fix = True, '', ''
    if pr is None:
        gaps.append('no pull request was opened')
    else:
        if pr.get('draft'):
            gaps.append('the pull request is a draft')
        body = str(pr.get('body') or '')
        if not body.strip():
            gaps.append('the pull-request body is empty')
        assignees = _assignees(pr)
        if assignees:
            gaps.append('the pull request carries assignees: {}'.format(
                ', '.join(assignees)))
        language_gap = _language_gap(body, language)
        if language_gap:
            gaps.append(language_gap)
        if template_text.strip():
            gaps.extend(_template_gaps(body, template_text))
        if expect_reviewer:
            reviewers = pr.get('reviewers')
            reviewers = ([str(login).lower() for login in reviewers]
                         if isinstance(reviewers, list) else [])
            if expect_reviewer.lower() not in reviewers:
                gaps.append('the reviewer {} is not requested'.format(expect_reviewer))
        branch_ok, branch_defect, title_fix = _branch_gap(pr, expected_branch)
    if status == 'completed':
        outcome = 'completed'
    elif status == 'failed' and pr is not None:
        outcome = 'completed'
        gaps.append('the completion gate failed: {}'.format(
            detail.get('error') or 'final_tools_gate_not_satisfied'))
    else:
        outcome = 'failed'
        gaps.append('the task is not in a terminal successful state: {}'.format(
            status or 'unknown'))
    if branch_defect:
        outcome = 'needs-decision'
    return {
        'key': key,
        'outcome': outcome,
        'pr': pr,
        'gaps': gaps,
        'branch_ok': branch_ok,
        'branch_defect': branch_defect,
        'title_fix': title_fix,
        'gate_failed': detail.get('error') == 'final_tools_gate_not_satisfied',
        'pr_template': bool(template_text.strip()),
        'send_back': pr is not None and bool(gaps) and not branch_defect,
    }


def render_value(value):
    """A report cell: empty rather than the word `None`."""
    return '' if value is None else str(value)


def plan(config, keys, issues, transitions, day, repo='', language='en', gate=None):
    """The whole batch: outcomes, resolved moves, prompts and spawn arguments.

    `issues` and `transitions` are the facts the skill gathered, keyed by issue
    key. A key missing from either one is `invalid` or `needs-decision` -- never
    a guess. Each ready spawn call carries its own filled prompt, because the
    spawned session cannot see the chat. `gate` is what the skill read before
    spawning: per key its open pull requests and the tasks this run recorded,
    plus `_batch`, the non-terminal tasks it could not tie to a key.
    """
    config = config if isinstance(config, dict) else {}
    delegate = config.get('delegate') if isinstance(config.get('delegate'), dict) else {}
    gate = gate if isinstance(gate, dict) else {}
    repo = repo or str(config.get('repo') or '')
    reviewer = str(delegate.get('reviewerLogin') or '')
    prefix_config = delegate.get('branchPrefix')
    prefix_config = 'auto' if prefix_config is None else str(prefix_config)
    ac_field = str(delegate.get('acField') or '')
    rules = delegate.get('promptRules')
    rules = rules if isinstance(rules, list) else []
    base_ref = str(config.get('baseRef') or '')
    max_batch = delegate.get('maxBatch')
    rows = []
    spawn_calls = []
    for key in keys:
        if not pr_title.key_ok(key):
            rows.append(batch_row(
                key, 'invalid',
                reason='the key is not a Jira key the PR-title check accepts: {!r}'.format(key)))
            continue
        issue = (issues or {}).get(key)
        outcome = issue_outcome(issue)
        if outcome == 'invalid':
            rows.append(batch_row(key, 'invalid', reason='the tracker returned no such issue'))
            continue
        facts = issue_facts(issue, ac_field)
        if outcome == 'needs-decision':
            rows.append(batch_row(key, 'needs-decision', current=facts['current'],
                                  reason='the issue is in a done category: reopen it first'))
            continue
        moves = {}
        blocked = None
        intent = 'start'
        for intent in INTENTS:
            override = str(delegate.get('{}Status'.format(intent)) or '')
            moves[intent] = resolve_status((transitions or {}).get(key), intent,
                                           override=override,
                                           current=facts['current'] if intent == 'start' else '')
            if moves[intent]['outcome'] == 'needs-decision':
                blocked = moves[intent]
                break
        if blocked is not None:
            rows.append(batch_row(key, 'needs-decision', current=facts['current'],
                                  reason='{}: {}'.format(intent, blocked['reason']),
                                  candidates=blocked['candidates']))
            continue
        entered = gate.get(key)
        entered = entered if isinstance(entered, dict) else {}
        prs = entered.get('open_prs') if isinstance(entered.get('open_prs'), list) else []
        tasks = entered.get('tasks') if isinstance(entered.get('tasks'), list) else []
        if prs:
            rows.append(batch_row(
                key, 'blocked', current=facts['current'], prs=prs,
                reason='an open pull request already carries this key'))
            continue
        if tasks:
            found = ', '.join(str(task.get('task_id')) for task in tasks)
            rows.append(batch_row(
                key, 'needs-decision', current=facts['current'], tasks=tasks,
                reason=('a task this run did not record is already running for this '
                        'key: {}').format(found)))
            continue
        prefix = branch_prefix(facts, prefix_config)
        branch, title = branch_and_title(key, facts, prefix)
        values = prompt_values(
            facts, key, repo, base_ref, branch, title, reviewer, language,
            branch_rule=branch_rule(prefix),
            acceptance=_acceptance_block(acceptance_criteria(facts, ac_field)),
            rules=rules)
        rows.append(batch_row(key, 'ready', current=facts['current'], branch=branch,
                              title=title, start=moves['start'], handoff=moves['handoff']))
        spawn_calls.append({
            'key': key,
            'repo_url': ('https://github.com/{}.git'.format(repo) if repo else ''),
            'repo': repo,
            'base_ref': base_ref,
            'preset': 'coder',
            'task_kind': 'agent',
            'context': {'jira_task': key},
            'idempotency_key': idempotency_key(key),
            'prompt': compose_prompt(values),
        })
    return {
        'day': day.isoformat(),
        'repo': repo,
        'reviewer': reviewer,
        'rows': rows,
        'spawn_calls': spawn_calls,
        'counts': counts(rows),
        'attribution_gap': [entry for entry in gate.get('_batch') or []
                            if isinstance(entry, dict)],
        'needs_confirmation': needs_confirmation(rows, max_batch),
        'max_batch': max_batch if isinstance(max_batch, int) else 5,
    }


def report(rows):
    """The batch table, one row per requested key, in the order given."""
    return [[row.get('key', ''), render_value(row.get('outcome')),
             render_value(row.get('branch')), render_value(_move(row, 'start')),
             render_value(_move(row, 'handoff')), render_value(row.get('reason'))]
            for row in rows]


def _move(row, intent):
    move = row.get(intent)
    if not isinstance(move, dict):
        return ''
    return '{} -> {}'.format(move.get('transition_id') or '-', move.get('target') or '?')
