# Sol Dev Team for ChatGPT and Codex

Sol Dev Team превращает один запрос в управляемый цикл разработки без внешних моделей и API-ключей:

```text
Главный Sol: требования, архитектура и решения
        ↓
Sol Coder: ограниченная реализация
        ↓
Sol Debugger: только если причина ошибки не доказана
        ↓
Sol Reviewer: независимая read-only проверка
        ↓
Главный Sol: подтверждённые исправления и приёмка
```

Плагин использует нативные подагенты ChatGPT/Codex. Для делегированных ролей он запрашивает `gpt-5.6-sol`, когда поверхность позволяет закрепить модель. Если закрепление недоступно, используется только доступная модель семейства Sol с явным сообщением о подмене; плагин не выдаёт другую модель за Sol. Внешние провайдеры, локальный MCP-сервер и настройка API-ключей удалены.

## Зачем нужен буфер

Главный чат хранит требования и решения. Шумные логи, результаты проверок и промежуточные отчёты остаются в отдельных agent threads. Компактное состояние задачи сохраняется вне репозитория в пользовательском каталоге Codex. При повторном исправлении плагин продолжает уже созданного Sol Coder вместо запуска нового агента и пересылки всей истории.

Это сокращает повторную передачу контекста, но не является обещанием фиксированной экономии токенов: фактический расход зависит от поверхности ChatGPT/Codex и сложности задачи.

## Автоматическая маршрутизация

- **Godot / игры** — сцены, gameplay, GDScript, C#, сохранения, симуляция, производительность и игровой UI.
- **Godot DevTool** — если MCP-сервер `godot-devtool` доступен, плагин использует редактор, runtime bridge, ввод и инспекцию состояния; иначе применяет CLI и проектные тесты.
- **UI / интерфейсы** — веб-интерфейсы, игровые HUD и меню, адаптивность, доступность и визуальная проверка.
- **Web** — frontend, backend, API и full-stack с браузерной проверкой.
- **General** — обычные задачи по коду с тем же циклом архитектуры, реализации и review.

## Review gate

Для нетривиальной реализации запускается новый независимый Sol Reviewer. Он не получает выводы кодера как истину, не изменяет файлы и проверяет:

- соответствие требованиям и границам задачи;
- корректность и регрессии;
- архитектуру и сопровождение;
- безопасность и данные;
- тесты и фактическую проверку;
- UI/UX и runtime-поведение, когда они входят в задачу.

После исправлений reviewer повторно проверяет только изменённый участок и открытые findings.

## Установка

```bash
codex plugin marketplace add putabatus/multi-model-dev-team
codex plugin add sol-dev-team@putabatus-model-team
```

После установки откройте новую задачу. Навыки могут выбираться автоматически, либо плагин можно вызвать явно:

```text
Используй $sol-dev-team и сделай эту задачу полным циклом с независимым review.
```

Для локального Codex один раз установите поставляемые read-only профили debugger и reviewer, указав абсолютный путь к установленному плагину:

```bash
python3 /absolute/path/to/sol-dev-team/scripts/install_agent_profiles.py
```

Скрипт добавляет `sol_debugger` и `sol_reviewer` в `~/.codex/agents/`, проверяет уже существующие профили побайтово и никогда их не перезаписывает. При конфликте он завершится с ошибкой: такой профиль нельзя считать read-only, пока пользователь не разрешит конфликт вручную. Плагин также проверяет одноимённые project-scoped профили в `.codex/agents/`, которые имеют приоритет над личными. После успешной установки откройте новую задачу Codex. В ChatGPT Work отдельный локальный sandbox недоступен, поэтому плагин дополнительно сравнивает digest проекта до и после каждой поведенчески read-only роли.

Для Godot DevTool установите и настройте его отдельно. Sol Dev Team обнаруживает доступные инструменты во время задачи и не требует жёсткой привязки к одному MCP-серверу.

## Основа и благодарности

Маршрутизация Godot-инструментов и подход с загрузкой только нужной поверхности возможностей основаны на [`Godot DevTool`](https://github.com/wangdiandao/godot-devtool) и его [`SKILL.md`](https://github.com/wangdiandao/godot-devtool/blob/main/skills/godot-devtool/SKILL.md), созданных [wangdiandao](https://github.com/wangdiandao). В частности, Sol Dev Team следует идеям предварительного вызова `get_godot_version`, фильтрованного `get_capabilities` с `includeSchemas: true`, раздельных editor/runtime-маршрутов и проверки поведения в запущенной игре.

Sol Dev Team не включает и не распространяет MCP-сервер Godot DevTool: это отдельный проект, который устанавливается пользователем самостоятельно. Спасибо автору Godot DevTool за основу Godot workflow.

## Безопасность

- Только один writable-агент работает с одной рабочей копией одновременно.
- В локальном Codex debugger и reviewer получают `sandbox_mode = "read-only"` через устанавливаемые профили. На поверхностях без такого контроля запрет остаётся поведенческим и дополнительно проверяется неизменностью digest проекта.
- Агенты не выполняют `commit`, `push`, `merge`, публикацию или смену ветки без прямой просьбы пользователя.
- Буфер принимает только компактную схему и отклоняет распространённые поля и форматы учётных данных, полные чаты, сырые логи и скрытые рассуждения. Автоматический фильтр не заменяет правило: секреты в буфер передавать нельзя.
- Разрушительные и внешние действия требуют отдельного разрешения.

## Автор и поддержка

Создано [putabatus](https://github.com/putabatus). Контакт: putabatus@mail.ru.

Поддержать развитие проекта и оставить чаевые: [Boosty](https://boosty.to/putabatus).

## English

Sol Dev Team is a ChatGPT/Codex-native architect, coder, on-demand debugger, and independent reviewer workflow. It routes Godot and game tasks, interfaces and UI, web applications, and general coding to focused skills. A compact local task buffer and continued coder threads reduce repeated context transfer. No external model provider or API key is required.

The Godot tool-routing workflow is based on [Godot DevTool](https://github.com/wangdiandao/godot-devtool) and its [router skill](https://github.com/wangdiandao/godot-devtool/blob/main/skills/godot-devtool/SKILL.md) by [wangdiandao](https://github.com/wangdiandao). Godot DevTool remains a separate dependency and is not bundled with this plugin. Created by [putabatus](https://github.com/putabatus); support the project on [Boosty](https://boosty.to/putabatus).

## License

[MIT](LICENSE)
