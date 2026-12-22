#!/usr/bin/env python3
"""Validate and apply a gate-7 review advisor decision record.

`artel-run-reviewer --advisor` dispatches `artel-advisor` after the ticket review
writes its fix tasks and before `run-reviewer` records them. The advisor writes
`.artel/run/<TICKET_ID>/review/advisor-r<ROUND>.md`; `check` validates it against
the open `## Code Review Fixes` tasks of the current review round, and `apply`
marks deferred/rejected tasks checked with their disposition.

Contract: docs/autonomous-run.md §18.

Usage:
  review_advisor.py check --decision PATH --tasklist PATH|- --round N
  review_advisor.py apply --decision PATH --tasklist PATH|- [--output PATH-]

`check` prints one JSON envelope on stdout. `apply` prints the rewritten tasklist
to stdout unless `--output PATH` names a file.

Exit codes:
  0  valid (check) / applied (apply)
  1  the decision record violates the contract — the JSON envelope on stdout
     carries the errors (check), or they go to stderr (apply)
  2  unprocessable input: unreadable or empty files, usage, or a tasklist with an
     open fix task outside the current review round's source heading
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tasklist_tasks  # noqa: E402

SECTIONS = ('Reasoning', 'Dispositions')
DECISIONS = ('continue', 'escalate')
DISPOSITIONS = ('fix', 'defer', 'reject')
META_LABELS = ('Review round', 'Decision')
SECTION = re.compile(r'^##(?!#)\s+(.*?)\s*$')
DISPOSITION = re.compile(r'^- (T\d+): (fix|defer|reject)\s+[—–-]\s*(.+?)\s*$')
HEADING_2 = re.compile(r'^##\s+')
HEADING_3 = re.compile(r'^###\s+(.+?)\s*$')
CHECKBOX = re.compile(r'^(- )\[([ xX])\]')


class InputError(Exception):
    """The tool cannot evaluate its input (exit 2)."""


def source_for_round(round_no):
    return re.compile(r'^review-(?:p\d+-)?r{}\b(?:-\d+)?$'.format(round_no))


def read_text(path, label):
    if path == '-':
        text = sys.stdin.read()
        if not text.strip():
            raise InputError('the {} on stdin is empty (empty_input)'.format(label))
        return text
    try:
        text = Path(path).read_text(encoding='utf-8')
    except (OSError, UnicodeDecodeError) as exc:
        raise InputError('cannot read the {} {}: {}'.format(label, path, exc))
    if not text.strip():
        raise InputError('the {} {} is empty (empty_input)'.format(label, path))
    return text


def unfenced_lines(text):
    lines = []
    fence = None
    for line in text.splitlines():
        stripped = line.lstrip(' ')
        if stripped.startswith('```') or stripped.startswith('~~~'):
            marker = stripped[:3]
            if fence is None:
                fence = marker
            elif stripped.startswith(fence):
                fence = None
            continue
        if fence is None:
            lines.append(line)
    return lines


def sections_of(lines):
    headings = []
    for index, line in enumerate(lines):
        match = SECTION.match(line)
        if match:
            headings.append((index, match.group(1)))
    found = []
    for position, (index, name) in enumerate(headings):
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        found.append((name, index, end))
    return found


def open_review_tasks(tasklist_text, round_no):
    """(tasks, errors): the open Code Review Fixes tasks for this round, in order."""
    sections = tasklist_tasks.parse_sections(tasklist_text)
    review = next((section for section in sections if section['heading'] == 'Code Review Fixes'),
                  None)
    tasks = []
    errors = []
    if review is None:
        return tasks, errors
    pattern = source_for_round(round_no)
    for task in review['tasks']:
        if task['done']:
            continue
        if not pattern.match(task['source']):
            errors.append('open Code Review Fixes task {} is under source {!r}, not this '
                          'review round ({})'.format(repr(task['text']), task['source'],
                                                     'review-r{}'.format(round_no)))
            continue
        tasks.append(task)
    return tasks, errors


def check_decision(text, tasklist_text, round_no):
    """(data, errors) for a gate-7 advisor decision against the open review tasks."""
    tasks, errors = open_review_tasks(tasklist_text, round_no)
    lines = unfenced_lines(text)
    meta = {}
    for label in META_LABELS:
        pattern = re.compile(r'^\*\*' + re.escape(label) + r':\*\*\s*(.*?)\s*$')
        values = [match.group(1) for line in lines
                  for match in [pattern.match(line)] if match]
        if not values:
            errors.append('advisor decision is missing the **{}:** line'.format(label))
        elif len(values) > 1:
            errors.append('advisor decision has {} **{}:** lines'.format(len(values), label))
        else:
            meta[label] = values[0]
    if 'Review round' in meta:
        raw = meta['Review round']
        try:
            parsed = int(raw)
        except ValueError:
            errors.append('advisor decision **Review round:** {!r} is not an integer'.format(raw))
        else:
            if str(parsed) != raw.strip() or parsed != round_no:
                errors.append('advisor decision **Review round:** {!r} does not match '
                              'round {}'.format(raw, round_no))
    decision = meta.get('Decision')
    if decision is not None and decision not in DECISIONS:
        errors.append('advisor decision **Decision:** must be one of {}, got {!r}'.format(
            '/'.join(DECISIONS), decision))
        decision = None

    found = sections_of(lines)
    by_name = {}
    for name, start, end in found:
        if name not in SECTIONS:
            errors.append('advisor decision has an unrecognized section: ## {}'.format(name))
            continue
        if name in by_name:
            errors.append('advisor decision has more than one ## {} section'.format(name))
            continue
        by_name[name] = (start, end)
    for name in SECTIONS:
        if name not in by_name:
            errors.append('advisor decision is missing the ## {} section'.format(name))

    if 'Reasoning' in by_name:
        start, end = by_name['Reasoning']
        if not '\n'.join(lines[start + 1:end]).strip():
            errors.append('advisor decision ## Reasoning is empty')

    dispositions = {}
    if 'Dispositions' in by_name:
        start, end = by_name['Dispositions']
        for line in lines[start + 1:end]:
            if not line.strip():
                continue
            match = DISPOSITION.match(line)
            if not match:
                errors.append('advisor decision ## Dispositions has an unexpected line: '
                              '{!r}'.format(line.strip()))
                continue
            anchor, disposition, reason = match.groups()
            if anchor in dispositions:
                errors.append('advisor decision dispositions {} more than once'.format(anchor))
                continue
            if not reason.strip():
                errors.append('advisor decision disposition for {} has no reason'.format(anchor))
            dispositions[anchor] = (disposition, reason.strip())

    expected_anchors = ['T{}'.format(index) for index in range(1, len(tasks) + 1)]
    if not tasks and 'Dispositions' in by_name:
        errors.append('there are no open Code Review Fixes tasks for review round {}'.format(
            round_no))
    for anchor in expected_anchors:
        if anchor not in dispositions:
            errors.append('advisor decision has no disposition for {}'.format(anchor))
    for anchor in sorted(dispositions):
        if anchor not in expected_anchors:
            errors.append('advisor decision dispositions unknown task anchor {}'.format(anchor))

    fix_count = sum(1 for value, _reason in dispositions.values() if value == 'fix')
    if decision == 'continue' and fix_count == 0:
        errors.append('a continue decision must leave at least one task to fix; use escalate '
                      'when nothing should be worked')
    counts = {name: 0 for name in DISPOSITIONS}
    for value, _reason in dispositions.values():
        counts[value] += 1
    data = {
        'decision': decision,
        'round': round_no,
        'tasks': len(tasks),
        'dispositions': counts,
    } if decision is not None else None
    return data, dispositions, tasks, errors


def render_apply(tasklist_text, round_no, dispositions):
    """The tasklist text with defer/reject boxes checked and their reasons kept."""
    out = []
    in_review = False
    source = None
    index = 0
    pattern = source_for_round(round_no)
    for line in tasklist_text.splitlines(keepends=True):
        raw = line.rstrip('\r\n')
        newline = line[len(raw):] or '\n'
        match = SECTION.match(raw)
        if match and not raw.startswith('###'):
            in_review = match.group(1) == 'Code Review Fixes'
            source = None
            out.append(line)
            continue
        heading = HEADING_3.match(raw)
        if heading:
            source = heading.group(1).strip('`').strip()
            out.append(line)
            continue
        checkbox = CHECKBOX.match(raw) if in_review and source and pattern.match(source) else None
        if checkbox and checkbox.group(2) == ' ':
            index += 1
            anchor = 'T{}'.format(index)
            disposition, reason = dispositions.get(anchor, ('fix', ''))
            if disposition in ('defer', 'reject'):
                raw = raw[:checkbox.start(2)] + 'x' + raw[checkbox.end(2):]
                out.append(raw + newline)
                out.append('  - Disposition: {} — {}{}'.format(disposition, reason, newline))
                continue
        out.append(line)
    return ''.join(out)


def emit(envelope, code):
    print(json.dumps(envelope, ensure_ascii=False))
    return code


def cmd_check(args):
    try:
        decision_text = read_text(args.decision, 'advisor decision')
        tasklist_text = read_text(args.tasklist, 'tasklist')
        if args.round < 1:
            raise InputError('--round must be a positive integer, got {}'.format(args.round))
    except InputError as exc:
        print('review_advisor.py: {}'.format(exc), file=sys.stderr)
        return emit({'ok': False, 'errors': [str(exc)]}, 2)
    data, _dispositions, _tasks, errors = check_decision(decision_text, tasklist_text, args.round)
    if errors:
        envelope = {'ok': False, 'errors': errors}
        if data is not None:
            envelope['data'] = data
        return emit(envelope, 1)
    data['path'] = args.decision
    return emit({'ok': True, 'data': data}, 0)


def cmd_apply(args):
    try:
        decision_text = read_text(args.decision, 'advisor decision')
        tasklist_text = read_text(args.tasklist, 'tasklist')
        if args.round < 1:
            raise InputError('--round must be a positive integer, got {}'.format(args.round))
    except InputError as exc:
        print('review_advisor.py: {}'.format(exc), file=sys.stderr)
        return 2
    data, dispositions, _tasks, errors = check_decision(decision_text, tasklist_text, args.round)
    if errors:
        print('review_advisor.py: {}'.format('; '.join(errors)), file=sys.stderr)
        return 1
    if data is None or data.get('decision') != 'continue':
        print('review_advisor.py: only a continue decision can be applied; an escalate '
              'decision changes no task', file=sys.stderr)
        return 1
    output = render_apply(tasklist_text, args.round, dispositions)
    if args.output in (None, '-'):
        sys.stdout.write(output)
        return 0
    try:
        Path(args.output).write_text(output, encoding='utf-8')
    except OSError as exc:
        print('review_advisor.py: cannot write {}: {}'.format(args.output, exc), file=sys.stderr)
        return 2
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog='review_advisor.py',
                                     description='Validate and apply a gate-7 review advisor '
                                                 'decision record.')
    sub = parser.add_subparsers(dest='command', required=True)
    check = sub.add_parser('check', help='validate a decision record against the tasklist')
    check.add_argument('--decision', required=True, help='the advisor decision record')
    check.add_argument('--tasklist', required=True, help='the phase-aware tasklist, or -')
    check.add_argument('--round', required=True, type=int, help='the review round number')
    apply_parser = sub.add_parser('apply', help='mark deferred/rejected tasks checked')
    apply_parser.add_argument('--decision', required=True, help='the advisor decision record')
    apply_parser.add_argument('--tasklist', required=True, help='the phase-aware tasklist, or -')
    apply_parser.add_argument('--round', required=True, type=int, help='the review round number')
    apply_parser.add_argument('--output', help='file to write instead of stdout')
    args = parser.parse_args(argv)
    try:
        return cmd_check(args) if args.command == 'check' else cmd_apply(args)
    except Exception as exc:
        print('review_advisor.py: internal error: {}'.format(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
