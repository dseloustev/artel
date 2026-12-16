#!/usr/bin/env python3
"""The PR-title rules shared by the Artel PR paths.

The rules mirror AdGuardSoftwareLimited/actions
`.github/workflows/check-pr-metadata.yml`: a title starts with a Jira ticket
key (`PROJ-123 Add feature`, the colon after the key optional) or is a release
title (`Release v1.2.3`), and every character is ASCII. The same workflow is
enforced organisation-wide as a required status check.

Pure library + a small CLI:

    pr_title.py check --title "AW-123 Add CSV export"   # JSON + exit 0/1
    pr_title.py compose --ticket AW-123 --summary "Add CSV export" \
        --branch feature/AW-123-add-csv-export          # prints the title
"""
import json
import re
import sys
import unicodedata

# The Jira and release patterns of check-pr-metadata.yml, verbatim.
JIRA_RE = re.compile(r'^[A-Z]+-[0-9]+:? .+')
RELEASE_RE = re.compile(
    r'^Release (?:[0-9A-Za-z._-]+ )?v[0-9]+\.[0-9]+\.[0-9]+(?:-[0-9A-Za-z.-]+)?$')
KEY_RE = re.compile(r'^[A-Z]+-[0-9]+$')
NON_ASCII_RE = re.compile(r'[^\x00-\x7F]')

# Common typography a translated tracker summary can carry. Replaced before
# the Unicode decomposition so spaces, dashes and quotes stay readable.
_REPLACEMENTS = (
    ('\u00a0', ' '), ('\u2007', ' '), ('\u202f', ' '),
    ('\u2010', '-'), ('\u2011', '-'), ('\u2012', '-'), ('\u2013', '-'),
    ('\u2014', '-'), ('\u2015', '-'), ('\u2212', '-'),
    ('\u2018', "'"), ('\u2019', "'"), ('\u201a', "'"), ('\u201b', "'"),
    ('\u201c', '"'), ('\u201d', '"'), ('\u201e', '"'), ('\u201f', '"'),
    ('\u2026', '...'),
)
_TITLE_LIMIT = 80


def ascii_text(value):
    """`value` reduced to printable ASCII with whitespace collapsed.

    Typographic punctuation is normalised to its ASCII spelling, accented Latin
    letters lose their marks through NFKD decomposition, and other non-ASCII
    characters (Cyrillic, emoji) are dropped.
    """
    text = str(value or '')
    for old, new in _REPLACEMENTS:
        text = text.replace(old, new)
    text = unicodedata.normalize('NFKD', text)
    text = text.encode('ascii', 'ignore').decode('ascii')
    return re.sub(r'\s+', ' ', text).strip()


def check(title):
    """The check-pr-metadata errors for `title`, or an empty list when valid."""
    title = str(title or '')
    errors = []
    if not JIRA_RE.match(title) and not RELEASE_RE.match(title):
        errors.append(
            'PR title must start with a Jira ticket number (e.g. "PROJ-123 Add feature") '
            'or be a release title (e.g. "Release v1.2.3"): {!r}'.format(title))
    non_ascii = sorted({char for char in title if NON_ASCII_RE.match(char)})
    if non_ascii:
        errors.append('PR title contains non-ASCII characters: {}'.format(
            ', '.join(repr(char) for char in non_ascii)))
    return errors


def key_ok(key):
    """Whether `key` has the Jira-key shape check-pr-metadata accepts."""
    return KEY_RE.match(str(key or '')) is not None


def _slug_from_branch(branch, key=''):
    """The words of a branch name with its path, key and separators removed."""
    text = ascii_text(branch)
    if '/' in text:
        text = text.rsplit('/', 1)[-1]
    if key and text.startswith(key + '-'):
        text = text[len(key) + 1:]
    else:
        text = re.sub(r'^[A-Z]+-[0-9]+-', '', text)
    return re.sub(r'[-_]+', ' ', text).strip()


def _fit(title, limit=_TITLE_LIMIT):
    """Trim a title to `limit` characters at a word boundary when possible."""
    if len(title) <= limit:
        return title
    head = title[:limit].rstrip()
    if ' ' in head:
        head = head.rsplit(' ', 1)[0].rstrip()
    return head or title[:limit].rstrip()


def compose(ticket_id, summary='', branch='', limit=_TITLE_LIMIT):
    """An ASCII `<TICKET_ID>: <summary>` title under `limit` characters.

    A non-ASCII summary is dropped; when no ASCII summary remains, the branch
    tail supplies the words, and empty input still yields a valid title.
    """
    key = ascii_text(ticket_id) or 'PROJ-1'
    words = ascii_text(summary)
    if not words:
        words = _slug_from_branch(branch, key) or 'Update'
    return _fit('{}: {}'.format(key, words), limit)


def _main(argv):
    if not argv:
        return _usage()
    command = argv[0]
    options = {}
    i = 1
    while i < len(argv):
        arg = argv[i]
        if arg in ('--title', '--ticket', '--summary', '--branch'):
            i += 1
            if i >= len(argv):
                return _usage()
            options[arg[2:]] = argv[i]
        else:
            return _usage()
        i += 1
    if command == 'check':
        if 'title' not in options:
            return _usage()
        errors = check(options['title'])
        print(json.dumps({'ok': not errors, 'title': options['title'],
                          'errors': errors}))
        return 0 if not errors else 1
    if command == 'compose':
        if 'ticket' not in options:
            return _usage()
        title = compose(options['ticket'], options.get('summary', ''),
                        options.get('branch', ''))
        print(title)
        return 0
    return _usage()


def _usage():
    print(json.dumps({'ok': False, 'errors': [
        'usage: pr_title.py check --title <title> | compose --ticket <KEY> '
        '[--summary <text>] [--branch <name>]']}))
    return 2


if __name__ == '__main__':
    sys.exit(_main(sys.argv[1:]))
