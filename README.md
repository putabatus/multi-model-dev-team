# Multi-Model Dev Team for Codex

Multi-Model Dev Team превращает Codex в управляемую команду разработки: Sol отвечает за архитектуру и приёмку, а модели для программирования, резерва, диагностики и ревью назначаются пользователем.

Версия 0.3 добавляет удобную настройку ролей и выбираемый режим **Gameplay Developer** для Godot Mono/C# с сохраняемыми задачами и сессиями.

Начиная с версии 0.4, Sol остаётся обычной основной моделью Codex. MiMo, Qwen, DeepSeek и пользовательские провайдеры скрыты за плагином и не заменяют Sol в режиме «Работа».

Чтобы включить команду для конкретной задачи, выберите **Multi-Model Dev Team** в разделе плагинов или явно вызовите `$multi-model-dev-team`. После активации Sol остаётся архитектором, использует навыки плагина и делегирует ограниченные задачи настроенным рабочим моделям.

## Настройка ролей

Напишите в Codex: `Открой настройки Model Team`.

В локальном интерфейсе можно назначить, какая модель отвечает за каждую часть работы:

- **Архитектор** — Sol; анализирует задачу, задаёт архитектуру и принимает итоговое решение.
- **Основной программист** — MiMo, Qwen, DeepSeek или пользовательский провайдер.
- **Резервный программист** — продолжает задачу при ручном переключении или техническом сбое основной модели.
- **Отладчик** — ищет первопричину сложных ошибок.
- **Ревьюер** — независимо проверяет реализацию перед завершением задачи.

Там же задаются режим работы по умолчанию, порог обязательного ревью и автоматический переход на резервную модель. Пользовательские OpenAI-compatible и локальные провайдеры после добавления сразу появляются в списках ролей. API-ключи сохраняются только в macOS Keychain.

## Gameplay Developer

Режим предназначен для:

- игровых механик и систем;
- фабричной симуляции, конвейеров, машин и логистики;
- Godot Mono и C#;
- исправления игровых ошибок;
- сохранений и миграций;
- игрового UI;
- рефакторинга и производительности.

Рабочий процесс:

```text
Sol: требования и архитектура
        ↓
MiMo: реализация в сохраняемой сессии
        ↓
Sol: проверка спецификации
        ↓
DeepSeek: независимое ревью при необходимости
        ↓
MiMo: подтверждённые исправления в прежней сессии
        ↓
Sol: финальная приёмка
```

Чтобы запустить режим, выберите skill `Gameplay Developer` или напишите:

```text
Используй Gameplay Developer для реализации этой механики в Godot Mono.
```

## Возможности

- MiMo как основной coding worker.
- Qwen как резервный coding worker.
- DeepSeek для root-cause диагностики и read-only ревью.
- Сохраняемые Gameplay Task и продолжение сессий между исправлениями.
- Отдельные процессы для features, bugs, systems, refactoring, saves и performance.
- Godot Mono/C# guardrails.
- Проверка фабричной симуляции, стабильных IDs и fixed-tick логики.
- Проверка совместимости сохранений.
- Один writable worker на рабочую папку.
- Собственные OpenAI-compatible провайдеры.
- Локальные модели через LM Studio и Ollama.
- API-ключи только в macOS Keychain.

## Установка

Требуются macOS и установленный Codex.

```bash
codex plugin marketplace add putabatus/multi-model-dev-team
codex plugin add multi-model-dev-team@putabatus-model-team
```

После установки полностью перезапустите Codex и откройте новую задачу.

## Настройка моделей

Напишите:

```text
Открой настройки Model Team
```

В локальном интерфейсе можно добавить ключи MiMo, Qwen и DeepSeek, подключить OpenAI Responses-compatible API, LM Studio или Ollama. Ключи не записываются в репозиторий или историю чата.

## Gameplay-инструменты

| Инструмент | Назначение |
|---|---|
| `start_gameplay_task` | Создать задачу и запустить MiMo/Qwen |
| `continue_gameplay_task` | Продолжить сессию подтверждёнными исправлениями |
| `review_gameplay_task` | Запустить read-only DeepSeek-ревью |
| `get_gameplay_task` | Получить состояние и отчёты |
| `list_gameplay_tasks` | Показать задачи проекта |
| `complete_gameplay_task` | Записать финальное решение Sol |

Низкоуровневые `mimo_code`, `qwen_code`, `deepseek_debug` и `custom_model_code` сохранены для общих задач и ручного управления.

## Безопасность

- Не вставляйте API-ключи в сообщения Codex.
- Плагин не содержит ключей автора или пользователей.
- DeepSeek Gameplay Review работает без изменения файлов.
- Workers не выполняют `commit`, `push`, `merge`, публикацию или смену ветки.
- Worker не может рекурсивно запускать других моделей через Model Team.
- Параллельная запись разрешается только в отдельных Git worktree.

## Автор и поддержка

Создано [putabatus](https://github.com/putabatus). Контакт: putabatus@mail.ru.

Поддержать развитие проекта: [Boosty](https://boosty.to/putabatus).

## License

[MIT](LICENSE)

---

## English

Multi-Model Dev Team coordinates Sol, MiMo, Qwen, DeepSeek, custom OpenAI Responses-compatible providers, LM Studio, and Ollama.

Version 0.4 keeps Sol as the normal active Codex model. MiMo, Qwen, DeepSeek, and custom providers remain private workers behind the explicitly invoked **Multi-Model Dev Team** plugin instead of appearing as replacements for Sol in Work mode. Gameplay tasks preserve worker sessions across correction rounds and include dedicated Godot, factory simulation, save compatibility, and performance skills.

Install:

```bash
codex plugin marketplace add putabatus/multi-model-dev-team
codex plugin add multi-model-dev-team@putabatus-model-team
```

Restart Codex, open a new task, and select `Gameplay Developer` or ask: `Open Model Team setup`.

Support development on [Boosty](https://boosty.to/putabatus).
