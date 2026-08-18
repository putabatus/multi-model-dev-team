# Multi-Model Dev Team for Codex

Персональная команда AI-моделей внутри Codex: Sol управляет работой, MiMo пишет основной код, Qwen используется как резерв, а DeepSeek помогает находить причины ошибок.

Плагин также позволяет подключать собственные облачные и локальные модели через удобный интерфейс без передачи API-ключей в чат.

## Возможности

- MiMo как основной coding worker.
- Qwen как резервный coding worker.
- DeepSeek для диагностики и поиска root cause.
- Собственные OpenAI-compatible провайдеры с Responses API.
- Локальные модели через LM Studio и Ollama.
- Нативный локальный интерфейс настройки в браузере.
- Безопасное хранение API-ключей в macOS Keychain.
- Блокировка одновременной записи нескольких моделей в один проект.
- Работа из любого проекта Codex.

## Установка

Требуются macOS и установленный Codex.

Откройте приложение Terminal и последовательно выполните:

```bash
codex plugin marketplace add putabatus/multi-model-dev-team
codex plugin add multi-model-dev-team@putabatus-model-team
```

Выбирать папку установки не нужно. Первая команда подключает публичный каталог плагинов с GitHub, а вторая автоматически скачивает и устанавливает Multi-Model Dev Team во внутреннее хранилище Codex текущего пользователя.

После установки полностью перезапустите Codex и откройте новую задачу. Чтобы открыть интерфейс настройки, напишите: `Открой настройки Model Team`.

## Настройка моделей

Напишите в Codex:

```text
Открой настройки Model Team
```

Плагин откроет локальную страницу, где можно:

- добавить ключи MiMo, Qwen и DeepSeek;
- подключить собственный API-провайдер;
- настроить локальную модель LM Studio или Ollama;
- удалить ключ или провайдера;
- проверить готовность подключения.

Ключи вводятся только в локальном интерфейсе и сохраняются в macOS Keychain. Они не записываются в репозиторий, конфигурацию плагина или историю чата.

## Собственные API

Произвольный облачный или локальный endpoint должен поддерживать OpenAI Responses API:

```text
POST /v1/responses
```

Старого endpoint `/v1/chat/completions` без поддержки Responses API недостаточно для пользовательского провайдера Codex.

После добавления провайдера, например с ID `my-coder`, напишите:

```text
Используй мою модель my-coder для реализации этой задачи
```

## Инструменты

| Инструмент | Назначение |
|---|---|
| `mimo_code` | Основная реализация |
| `qwen_code` | Резервная реализация |
| `deepseek_debug` | Диагностика и минимальный безопасный fix |
| `custom_model_code` | Запуск пользовательской или локальной модели |
| `open_model_team_setup` | Открытие интерфейса настройки |
| `model_team_credentials_status` | Проверка подключений без раскрытия ключей |
| `model_team_status` | Проверка занятого проекта |

## Безопасность

- Не вставляйте API-ключи в сообщения Codex.
- Плагин не содержит ключей автора или пользователей.
- Каждый пользователь добавляет собственные ключи локально.
- DeepSeek работает без изменения файлов, пока исправление явно не разрешено.
- Coding workers не выполняют `commit`, `push` или `merge`.

## Автор

Создано [putabatus](https://github.com/putabatus).

## Поддержать проект

Если плагин оказался полезен, можно оставить чаевые и поддержать дальнейшую разработку на Boosty:

**[Поддержать putabatus на Boosty](https://boosty.to/putabatus)**

## License

[MIT](LICENSE)

---

## English

Multi-Model Dev Team lets Codex coordinate MiMo, Qwen, DeepSeek, custom OpenAI Responses-compatible providers, LM Studio, and Ollama. API keys are entered through a local setup page and stored only in macOS Keychain.

Install:

```bash
codex plugin marketplace add putabatus/multi-model-dev-team
codex plugin add multi-model-dev-team@putabatus-model-team
```

Restart Codex, start a new task, and ask: `Open Model Team setup`.

Support development on [Boosty](https://boosty.to/putabatus).
