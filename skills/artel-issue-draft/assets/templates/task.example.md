# A worked task example

One input, and the description [task.template.md](task.template.md) renders from it in an `en`
host and in an `ru` host. Read it when the template's rules alone leave a section's tone or
granularity open. Headings and table labels come from `headings.json`.

## Input

> Add CSV export to the transaction-history screen. Platform — All. Design file:
> https://figma.com/design/abc. There is no endpoint yet; the backend part comes later.

## Output in an `en` host (`language.pr: "en"`)

```text
h2. Task description:
Add CSV export to the transaction-history screen: a control in the screen header that writes the
rows the current filter shows to a file on the device.

h2. Technical details:
The export runs on the client from the rows already loaded; no request is added. The file is named
`transactions-<yyyy-mm-dd>.csv`, and the delimiter is a comma with the header row written first.
The backend export is out of scope and tracked separately.

|*Platform*|All|
|*URLs*| |
|*Figma*|Export control: https://figma.com/design/abc|
|*Notion*| |

h2. AC:
- The control is hidden while the filter returns no rows.
- The file carries exactly the columns the list shows, in the list's order.
- A second export overwrites the day's file instead of appending to it.

h2. Additional:
- Check a list longer than 1000 rows before release.
```

## Output in an `ru` host (`language.pr: "ru"`)

```text
h2. Описание задачи:
Добавить экспорт CSV на экран истории транзакций: элемент в шапке экрана, который записывает
строки текущего фильтра в файл на устройстве.

h2. Технические детали:
Экспорт выполняется на клиенте из уже загруженных строк, новый запрос не добавляется. Файл
называется `transactions-<yyyy-mm-dd>.csv`, разделитель — запятая, строка заголовков пишется
первой. Экспорт на бэкенде вне рамок задачи и отслеживается отдельно.

|*Платформа*|All|
|*URLs*| |
|*Figma*|Элемент экспорта: https://figma.com/design/abc|
|*Notion*| |

h2. AC:
- Элемент скрыт, пока фильтр не возвращает ни одной строки.
- Файл содержит ровно те колонки, что показывает список, в его порядке.
- Повторный экспорт перезаписывает файл текущего дня, а не дописывает в него.

h2. Дополнительно:
- Проверить список длиннее 1000 строк перед релизом.
```
