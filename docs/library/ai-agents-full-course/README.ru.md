# AI Agents Full Course — русская карта инженерного курса

**Источник:** [justxor/Aiagentsfullcourse](https://github.com/justxor/Aiagentsfullcourse)  
**Язык оригинала:** русский. **Формат:** инженерный курс на GitHub; это не отдельная книга O'Reilly.  
**Назначение:** каталогизация внешнего источника в библиотеке Алины-аналитика с трассировкой к артефактам OTUS.

## Правовой статус и способ включения

По результатам просмотра дерева исходного репозитория (54 элемента) файл `LICENSE` и явное лицензионное разрешение не найдены. Поэтому здесь приведены **ссылки, собственная карта применения и план испытаний**, а не копия README, кода, лабораторных работ или шаблонов. Публичная доступность исходного репозитория не означает разрешение на перепубликацию. Копирование оригинальных файлов возможно после подтверждения условий правообладателя.

## Модули → проектирование и реализация Алины

| Модуль | Тема | Куда применяем |
|---|---|---|
| [01-agent-basics](https://github.com/justxor/Aiagentsfullcourse/tree/main/01-agent-basics) | Основы агента | C4 Component, LangGraph State, ограничения шагов |
| [02-tool-calling](https://github.com/justxor/Aiagentsfullcourse/tree/main/02-tool-calling) | Инструменты | Tool contracts, JSON schema, retries, idempotency |
| [03-planning](https://github.com/justxor/Aiagentsfullcourse/tree/main/03-planning) | Планирование | Agent Loop, Plan-and-Solve, Sequence |
| [04-memory](https://github.com/justxor/Aiagentsfullcourse/tree/main/04-memory) | Память | Checkpointer, memory policy, ACL |
| [05-rag](https://github.com/justxor/Aiagentsfullcourse/tree/main/05-rag) | RAG | Hybrid retrieval, chunking, reranking; расширить до GraphRAG |
| [06-mcp](https://github.com/justxor/Aiagentsfullcourse/tree/main/06-mcp) | MCP | Интерфейсы инструментов, доверенные границы |
| [07-multi-agent](https://github.com/justxor/Aiagentsfullcourse/tree/main/07-multi-agent) | Мультиагентность | ADR: один orchestrator против нескольких агентов |
| [08-sandboxes](https://github.com/justxor/Aiagentsfullcourse/tree/main/08-sandboxes) | Песочницы | Изоляция инструментов, no-egress, ресурсы |
| [09-evals](https://github.com/justxor/Aiagentsfullcourse/tree/main/09-evals) | Оценка качества | Golden set, benchmark, regression gates |
| [10-observability](https://github.com/justxor/Aiagentsfullcourse/tree/main/10-observability) | Наблюдаемость | OTel, traces, metrics, dashboards |
| [11-security](https://github.com/justxor/Aiagentsfullcourse/tree/main/11-security) | Безопасность | Threat model, prompt injection, chunk/node ACL |
| [12-cost-optimization](https://github.com/justxor/Aiagentsfullcourse/tree/main/12-cost-optimization) | Стоимость | TCO, кэш, маршрутизация, стоимость принятого ответа |
| [13-production](https://github.com/justxor/Aiagentsfullcourse/tree/main/13-production) | Эксплуатация | Deploy, версии, rollback, SLO |
| [14-agent-failures](https://github.com/justxor/Aiagentsfullcourse/tree/main/14-agent-failures) | Отказы | Failure taxonomy, state recovery, fallback |

## Дополнительные разделы

- [Лабораторные работы](https://github.com/justxor/Aiagentsfullcourse/tree/main/labs) — сверять с нашими тестовыми паспортами;
- [Проекты](https://github.com/justxor/Aiagentsfullcourse/tree/main/projects) — примеры end-to-end сценариев;
- [Бенчмарки](https://github.com/justxor/Aiagentsfullcourse/tree/main/benchmarks) — сравнение реализаций;
- [Чек-листы](https://github.com/justxor/Aiagentsfullcourse/tree/main/checklists) — preflight, code review, эксплуатация;
- [Антипаттерны](https://github.com/justxor/Aiagentsfullcourse/tree/main/anti-patterns) — реестр рисков и типовых ошибок;
- [Шаблоны](https://github.com/justxor/Aiagentsfullcourse/tree/main/templates) — оценить возможность использования после проверки условий лицензии.

## Привязка к выпускному заданию OTUS

| Требование | Модули источника | Наше доказательство |
|---|---|---|
| C4 L3: Planner, Memory, Tools | 01–04, 06 | Component + Sequence + код LangGraph |
| State machine вместо линейной цепочки | 01, 03 | Трасса переходов, checkpoint/retry |
| GraphRAG | 05 и отдельные специализированные источники | Graph query + linked evidence, vector-only baseline |
| Автономный контур | 08, 11, 13 | Offline deployment и no-egress test |
| Авторизация User A / User B | 06, 08, 11 | Негативные тесты на уровне документа, чанка и ребра графа |
| Observability | 10 | OTel traces + metrics + dashboards |
| Качество и стоимость | 09, 12 | Eval report, RPS, p95, cost per accepted answer |
| Эксплуатация и отказоустойчивость | 13–14 | Runbook, тест восстановления и ограничения агента |

## Правило реализации

1. Изучить конкретный модуль источника и первичные спецификации используемых технологий.
2. Выделить исходный инженерный метод, ограничения и альтернативы.
3. Оформить наш ADR и интерфейсный контракт.
4. Написать собственную реализацию для автономного GraphRAG Алины с центральной политикой доступа.
5. Испытать end-to-end и закрепить evidence: версия кода, контрольная сумма, метрики, результаты безопасности.

**Статус:** REGISTERED / NOT_IMPLEMENTED. Этот файл не является подтверждением готовности кода.

## Происхождение

Все права на материалы [justxor/Aiagentsfullcourse](https://github.com/justxor/Aiagentsfullcourse) остаются у соответствующих правообладателей. Эта карта составлена самостоятельно для учебного и проектного ориентирования.