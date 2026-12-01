"""bratishka-return: the hand-back that returns a bot task to a human.

A task the duty reviewer cannot review without substantially understanding it --
or whose requirements have to be clarified first -- belongs to a person, not to
the bot. Handing it back is one decision and four writes: the pull request is
closed with the reason written out, the reason is left on the ticket, the ticket
goes back to its queue status, and its labels stop the bot picking it up again.

The engine holds no tracker client: the tracker is reached only through the
host's MCP tools, which only a skill can call. So the skill gathers the issue,
its labels and its transitions and this module decides from them -- whether the
pull request may be returned at all, which move the ticket needs, which label
operations are still outstanding, and the two comments the run leaves behind.

Pure library: no CLI, no network, no config loading, no third-party imports.

Contract: docs/bratishka-duty.md (`## Returning a task to a human`),
docs/tracker-status.md (the `return` intent), docs/config.md
(`bratishka.return`).
"""
import bratishka_delegate
import bratishka_rules
import bratishka_testing

# The comment marker that makes a closed pull request recognisable on a later
# run, so a hand-back that died between its writes can be finished instead of
# refused as `not-open`. It lives in the close comment, never in the title.
MARKER = '<!-- artel:return-to-human -->'
# The status intent of docs/tracker-status.md this module resolves.
INTENT = 'return'
# Every outcome a plan can end in. Only `ready` and `closed-by-handback` let the
# skill continue; the rest stop with the reason the plan carries.
OUTCOMES = ('ready', 'closed-by-handback', 'not-open', 'wrong-author',
            'testing-pr', 'bot-working', 'invalid', 'needs-decision')


def ticket_key(pr, given=''):
    """The ticket key the run works on: the given one, else the pull request's."""
    if str(given or '').strip():
        return str(given).strip()
    found = bratishka_testing.ticket_of((pr or {}).get('title'))
    return '' if found in ('', '\u2014') else found


def issue_payload(document, key):
    """The issue payload from either shape the skill may have written.

    The skill gathers the `jira_get_issue` answer; it may write it raw or keyed
    by issue key the way `delegate-plan`'s `issues.json` is. Both are accepted,
    and anything else is no facts at all.
    """
    if not isinstance(document, dict):
        return None
    if isinstance(document.get('fields'), dict):
        return document
    inner = document.get(key) if key else None
    if isinstance(inner, dict) and isinstance(inner.get('fields'), dict):
        return inner
    return None


def issue_labels(issue):
    """The issue's labels, in the order the tracker returned them."""
    fields = issue.get('fields') if isinstance(issue, dict) else None
    fields = fields if isinstance(fields, dict) else {}
    return [item for item in fields.get('labels') or [] if isinstance(item, str)]


def label_ops(labels, config):
    """The label operations the hand-back still has to perform.

    `add`/`remove` are only the operations that change something: a label the
    issue already carries is `already_present`, one it never carried is
    `not_present`, and neither is applied. Empty `add` and `remove` mean the
    labels are already right and the ticket needs no label write.
    """
    block = config.get('return') if isinstance(config, dict) else None
    block = block if isinstance(block, dict) else {}
    have = set(labels or [])
    wanted_add = list(block.get('addLabels') or [])
    wanted_remove = list(block.get('removeLabels') or [])
    return {
        'add': [label for label in wanted_add if label not in have],
        'remove': [label for label in wanted_remove if label in have],
        'already_present': [label for label in wanted_add if label in have],
        'not_present': [label for label in wanted_remove if label not in have],
    }


def carries_marker(comments):
    """Whether any issue comment on the pull request is a hand-back close."""
    for comment in comments or []:
        if MARKER in str((comment or {}).get('body') or ''):
            return True
    return False


def _text(value):
    return str(value or '').strip()


def issue_url(issue):
    """The issue's human URL, from `url` or from Jira's REST `self`.

    `self` is an API endpoint (`.../rest/api/3/issue/10001`), which a reader
    cannot open; the browse URL is the same origin with `browse/<KEY>`. Anything
    that is not a REST path is returned as it is.
    """
    if not isinstance(issue, dict):
        return ''
    direct = _text(issue.get('url'))
    if direct:
        return direct
    self_url = _text(issue.get('self'))
    key = _text(issue.get('key'))
    if '/rest/' in self_url and key:
        return self_url.split('/rest/', 1)[0] + '/browse/' + key
    return self_url


def compose_pr_comment(pr, key, issue_url, reason):
    """The close comment: the sentence the rule asks for, the reason, the marker."""
    head = _text((pr or {}).get('head')) or 'the pull request branch'
    lines = ['Handed back to a human.',
             '',
             'A human should do this task, not the bot, because:',
             '',
             _text(reason),
             '',
             'Closed unmerged. The branch `{}` is left in place, so the bot\'s work '
             'is not lost.'.format(head)]
    if issue_url:
        lines.append('Tracked in {} — {}'.format(key, issue_url))
    lines += ['', MARKER]
    return '\n'.join(lines)


def compose_ticket_comment(pr, reason):
    """The ticket comment: the same reason, anchored to the closed pull request."""
    url = _text((pr or {}).get('url')) or '#{}'.format((pr or {}).get('number'))
    head = _text((pr or {}).get('head')) or 'the bot branch'
    return '\n'.join([
        'A human should do this task, not the bot, because:',
        '',
        _text(reason),
        '',
        'The bot\'s pull request {} is closed unmerged; the branch `{}` stays in '
        'place.'.format(url, head),
    ])


def plan(pr, key, issue, transitions, config, reason, comments=None,
         active_tasks=None, status=''):
    """Decide one hand-back; writes nothing.

    `pr` is the normalized pull request, `issue` the gathered `jira_get_issue`
    answer, `transitions` the `jira_get_transitions` answer, `reason` the text the
    person wrote. `comments` is the pull request's issue comments, read only when
    it is already closed; `active_tasks` is the dashboard's live-task list, and
    `None` means the dashboard could not be read, which is a warning and never a
    silent pass.

    `outcome` is the verdict; `ready` and `closed-by-handback` are the only ones
    the skill continues from, and `closed-by-handback` continues only with the
    ticket writes -- the pull request is closed already. `status` is the run's own
    override of `bratishka.return.status`, for the status the person chose when the
    aliases resolved nothing.
    """
    config = config if isinstance(config, dict) else {}
    pr = pr if isinstance(pr, dict) else {}
    state = _text(pr.get('state')).upper()
    facts = bratishka_delegate.issue_facts(issue) if issue else {
        'summary': '', 'description': '', 'url': '', 'current': '', 'done': False}
    result = {
        'pr': {
            'number': pr.get('number'),
            'title': _text(pr.get('title')),
            'url': _text(pr.get('url')),
            'head': _text(pr.get('head')),
            'author': _text(pr.get('author')),
            'state': state,
        },
        'key': _text(key),
        'outcome': 'ready',
        'reason': '',
        'status': {'from': facts['current'], 'to': ''},
        'move': None,
        'labels': None,
        'comments': None,
        'marker': MARKER,
        'warnings': [],
    }

    if not result['key']:
        result.update(outcome='invalid',
                      reason='no ticket key: pass it, or put it in the pull request title')
        return result
    if issue is None:
        result.update(outcome='invalid',
                      reason='no issue facts were gathered for {}'.format(result['key']))
        return result

    if state != 'OPEN':
        if carries_marker(comments):
            result.update(outcome='closed-by-handback',
                          reason='the pull request is already closed by a hand-back')
        else:
            result.update(outcome='not-open',
                          reason='the pull request is {}, not open'.format(
                              state or 'in an unknown state'))
            return result
    else:
        bot = _text(config.get('botLogin'))
        author = result['pr']['author']
        if bot and author != bot:
            result.update(outcome='wrong-author',
                          reason='the pull request was opened by {!r}, not by {!r}'.format(
                              author or 'an unknown login', bot))
            return result
        if bratishka_rules.is_testing_pr(pr, config):
            result.update(outcome='testing-pr',
                          reason='the pull request is a testing PR; '
                                 '/artel-bratishka-cancel-testing-pr closes those')
            return result
        if active_tasks:
            task = active_tasks[0] if isinstance(active_tasks[0], dict) else {}
            result.update(
                outcome='bot-working',
                reason='the bot is still working this pull request: task {} is {}'.format(
                    task.get('id') or 'unknown', task.get('status') or 'active'),
                active_tasks=list(active_tasks))
            return result
        if active_tasks is None:
            result['warnings'].append('task-state-unknown')

    if facts['done']:
        result.update(outcome='needs-decision',
                      reason='the ticket is done; reopening it is the person\'s decision')
        return result

    result['move'] = bratishka_delegate.resolve_status(
        transitions or [], INTENT,
        override=_text(status) or _text((config.get('return') or {}).get('status')),
        current=facts['current'])

    result['status']['to'] = _text(result['move'].get('target'))
    result['labels'] = label_ops(issue_labels(issue), config)
    result['comments'] = {
        'pr': compose_pr_comment(pr, result['key'], issue_url(issue), reason),
        'ticket': compose_ticket_comment(pr, reason),
    }
    if result['move']['outcome'] == 'needs-decision':
        result.update(outcome='needs-decision', reason=result['move']['reason'])
    return result
