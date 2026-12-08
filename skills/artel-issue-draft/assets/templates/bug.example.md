# A worked bug example

One input, and the description [bug.template.md](bug.template.md) renders from it in an `en`
host and in an `ru` host. Read it when the template's rules alone leave a section's tone or
granularity open. The headings come from `headings.json`; the separator stays `----` in both
(the team asset's `---` is the recorded deviation, see
[the markup reference](../references/jira-wiki-markup.md#blocks)).

## Input

> On iOS 18.1, build 1.4.2 (88), the Receive screen shows an empty area instead of the QR code.
> Steps: open the app, open Receive. It should show a QR code with the current address. Nothing in
> the logs, no error on screen.

## Output in an `en` host (`language.pr: "en"`)

```text
The QR code does not appear on the Receive screen — the code area stays empty.
----

h2. Environment:
iPhone 15 / iOS 18.1 / 1.4.2 (88)

h2. Steps to reproduce:
# Open the app
# Open the Receive screen

h2. Expected result:
A QR code carrying the current receive address is shown.

h2. Actual result:
The code area stays empty. No error is shown on screen and nothing is logged.
```

## Output in an `ru` host (`language.pr: "ru"`)

```text
QR-код не отображается на экране Receive — область кода остаётся пустой.
----

h2. Окружение:
iPhone 15 / iOS 18.1 / 1.4.2 (88)

h2. Шаги воспроизведения:
# Открыть приложение
# Открыть экран Receive

h2. Ожидаемый результат:
Отображается QR-код с текущим адресом получения.

h2. Фактический результат:
Область кода остаётся пустой. Ошибка на экране не показана, в лог ничего не пишется.
```

The technical-details block is absent in both renders: its slot is empty and the block is
`optional`. A source with a suspected cause or a log would add the map's technical-details
heading as the last section.
