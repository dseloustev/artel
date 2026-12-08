<!-- issue-draft epic template. The template is the description's skeleton. Each block's
     rule is the HTML comment directly before its heading and slot (or before its first table
     row): the first word is required, keep or optional, the rest says what fills it. Comments
     never appear in the output. Headings and table labels render through headings.json for
     language.pr, markup in the tracker.adapter dialect. The section order mirrors the team
     asset (ai-plugins plugins/flutter, flutter-jira-formatting v0.3.0); the team writes its
     separator as `---`, but Jira wiki renders a rule only from `----`, so `----` stays. -->

----
<!-- keep, table. The `----` line above opens the description — it is the Confluence rule the
     team epic starts with, and it always stays. All six rows, always, in this order; labels
     NOT bold, each label keeps its bracketed hint. The first three rows are a user story; each
     value is a first-person phrase that opens with its row's lead-in: "I as <role>",
     "Want <capability>", "So that <value>". The role keeps the source's own word for it. Never
     invent the role, the capability or the value: an unstated one leaves its cell empty. When
     the source means end users without naming a role, the role is User. Platform: the
     platforms the source names, else All (verbatim). Notion and Figma: every such link, one
     per line inside the cell as "<what it is>: <url>"; a note the source gives instead ("will
     come later") is kept as written. -->
| As [user role] | $ROLE |
| I want [what they want to do] | $CAPABILITY |
| So that [what value it brings] | $VALUE |
| Platform | $PLATFORM |
| Notion | $NOTION |
| Figma | $FIGMA |

<!-- keep. The heading renders from headings.json for language.pr; an unmapped language keeps
     this literal. Bullets: what must be delivered for the epic to count as done — edge cases,
     UX, errors, behaviour across scenarios — only as the source or the author's answers state. -->
## Acceptance Criteria:
$ACCEPTANCE

<!-- keep. Bullets: API endpoints and other links as "<what it is>: <url>", testing
     instructions, scope examples, definition of done, other notes from the source; retrieved
     decisions and relations (the skill's §6). -->
## Additional:
$ADDITIONAL

<!-- optional. "Source: <repo-relative path>" only when the input was a file. -->
$SOURCE
