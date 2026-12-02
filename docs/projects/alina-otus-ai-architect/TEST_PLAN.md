# Qualification / ПМИ — план первой приёмки

**Статус:** NOT RUN. Все перечисленные испытания запланированы, результатов ещё нет.

| ID | Цель | PASS условие | Evidence |
|---|---|---|---|
| T-01 | Полностью автономная работа | При отключённом egress запрос проходит; внешних API-вызовов нет | Network capture + traces |
| T-02 | Извлечение знаний | Документ разбит на чанки и сущности; указан provenance | Gold fixture + graph snapshot |
| T-03 | Настоящий GraphRAG | Ответ доказательно использует multi-hop графовые связи | Cypher query + sources |
| T-04 | Права User A / User B | User B не видит текст, метаданные и производные факты User A | Negative tests + filtered traces |
| T-05 | Stateful Workflow | Повтор/сбой приводит к ожидаемому переходу и безопасному восстановлению | LangGraph checkpoints |
| T-06 | Observability | Trace ID связывает Gateway, retrieval, serving и ответ | OTel / Jaeger |
| T-07 | Load | Измерены RPS, p50/p95 latency, tokens/sec на заданном железе | Benchmark + system metrics |
| T-08 | Reproducible install | Установка по README на чистом окружении успешна | Install log + versions |

Отдельно измерять quality / latency / cost на одном корпусе для Vector RAG baseline, GraphRAG и Agentic GraphRAG. Сравнение проводить при одинаковых условиях. Безопасность и качество — ограничения оптимизации, не предмет компромисса ради низкой цены.