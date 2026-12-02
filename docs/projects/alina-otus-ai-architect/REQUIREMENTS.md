# SRS / RTM — требования к MVP (baseline)

**Источник:** текст выпускного задания OTUS, предоставленный студентом 2 декабря 2026 года. Требования ещё не согласованы преподавателем.

| ID | Требование | Архитектурное доказательство | Приёмка |
|---|---|---|---|
| OT-01 | C4 Context | C4 L1 | Review |
| OT-02 | C4 Container | C4 L2 | Review |
| OT-03 | C4 Component | C4 L3 | Review |
| OT-04 | Четыре уровня C4 | C4 L4 выбранного критичного компонента | Уточнить у преподавателя |
| OT-05 | Deployment: GPU, DMZ/Internal, Vault, балансировка | Deployment | Review + topology proof |
| OT-06 | User → Guardrails → Rerank → Agent Loop → Tools → Response | Sequence | OTel trace |
| OT-07 | Документы/чанки/векторы/сессии/логи/RBAC | ER | Schema tests |
| OT-08 | Data Flow Diagram | DFD | Review (блокирующий) |
| OT-09 | ADR с trade-off analysis | ADR register | Decision review |
| OT-10 | Локальный LLM server vLLM/SGLang/TGI, квантование, KV-cache | Deployment + ADR | Benchmarks |
| OT-11 | Русскоязычная open-weight модель | ADR models | Golden set |
| OT-12 | Self-hosted vector DB | ADR storage | Local deployment |
| OT-13 | Stateful orchestration | C4 L3 + state diagram | Trace / recovery |
| OT-14 | OTel, Prometheus/Grafana | Observability | Dashboard evidence |
| OT-15 | Реальный GraphRAG | KG schema, retriever code | Graph traversal test |
| OT-16 | Input/output guardrails | Security design | Injection/PII tests |
| OT-17 | User B не читает секретные данные User A | ACL enforcement | Negative security tests |
| OT-18 | Air-gapped / no external API | Deployment | Deny-egress test |
| OT-19 | Control Plane / Data Plane | C4 L2 | Architecture review |
| OT-20 | Monorepo /infra /backend /docs | Repo layout | Reproducible build |
| OT-21 | Видео 5–7 минут | Demo script | Traces + graph + serving logs |
| OT-22 | Нагрузочный отчёт | Benchmark | RPS + latency |
| OT-23 | Сдать ≥ 8 дней до защиты | Plan | Date confirmation |
| OT-24 | Streaming (желательно) | API contract | Stream tests |
| OT-25 | LLM-as-Judge (желательно) | Evaluation design | Offline judge benchmark |

## Границы первой итерации
В MVP реализуем один end-to-end сценарий с ограниченным тестовым корпусом, минимальной онтологией (3–4 базовых типа узлов), локальной LLM и серверной авторизацией. Не обещаем ERP/CRM/СЭД как готовые интеграции: пока они отражаются в контекстной модели как будущие адаптеры.

## Статусы
NOT STARTED → PROPOSED → IMPLEMENTED → TESTED → ACCEPTED. Реальные результаты сейчас не заявлены.