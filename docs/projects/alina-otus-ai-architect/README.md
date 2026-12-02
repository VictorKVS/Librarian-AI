# ALINA / OTUS — Enterprise AI Architecture & GraphRAG

**Проект:** выпускная работа OTUS «Архитектор ИИ» / автономное корпоративное аналитическое ядро «Алина».  
**Версия:** Architecture Baseline v0.1 · 2026-12-02.  
**Состояние:** **PROPOSED / NOT IMPLEMENTED / NOT QUALIFIED**.

> Это публичная временная витрина архитектурных материалов в существующем репозитории-библиотеке. Рабочий исходный код и доказательства испытаний должны храниться в отдельном репозитории проекта после его создания. Не считать материалы работающим MVP.

## Задача
Спроектировать и реализовать полностью локальную (on-premise/air-gapped) систему анализа корпоративных знаний: ingest документов и мультимодальных данных, извлечение сущностей/отношений, Neo4j knowledge graph, Qdrant vector retrieval, stateful LangGraph agent, локальная LLM, доказуемая авторизация и ссылки на источники.

**Сквозной демонстрационный сценарий:** запрос по пункту нормативного документа за период → выбор редакции → поиск мероприятий и доказательств → защищённый графовый поиск → проект аналитической справки.

## Навигация
- [Требования OTUS и ограничения MVP](REQUIREMENTS.md)
- [Предварительная архитектура и схемы](ARCHITECTURE.md)
- [Реестр ADR](ADR_REGISTER.md)
- [План испытаний](TEST_PLAN.md)

## Архитектурные ограничения
- Запрет на OpenAI/Anthropic и прочие внешние API при работе в air-gapped контуре.
- Настоящий GraphRAG, не только vector RAG.
- User B не должен получить защищённую информацию User A, включая косвенные признаки.
- Control Plane отделён от Data Plane.
- LangGraph/state machine, не линейный вызов LLM.
- Обязательны Deployment Diagram и DFD.

## Целевой monorepo
```text
ALINA_OTUS_AI_Architect/
  backend/       # FastAPI, LangGraph, ingestion, authorized retrieval
  infra/         # Docker Compose / Helm, local models, storage
  docs/          # SRS, ADD, C4, ADR, threat model, ПМИ, TCO
  tests/         # acceptance, security, end-to-end, load
  evidence/      # протоколы проведённых испытаний без закрытых данных
```

## Следующий gate
G0: согласовать границы MVP с преподавателем. G1: утвердить C4 L1–L4, Deployment, Sequence, ER, DFD и ADR. Далее — тесты, сквозная реализация и qualification.

**Исходные учебные источники** каталогизированы в [Librarian-AI](../../library/).