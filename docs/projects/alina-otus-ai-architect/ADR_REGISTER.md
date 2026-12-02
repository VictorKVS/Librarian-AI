# ADR register — архитектурные решения (план)

Все решения в статусе PROPOSED, без проведённых сравнительных испытаний.

| ADR | Decision | Alternatives and test |
|---|---|---|
| ADR-001 | Control Plane / Data Plane and service boundaries | Modular monolith vs microservices; deployment and security |
| ADR-002 | Document ingestion and OCR | Layout/OCR alternatives; structure accuracy |
| ADR-003 | Knowledge graph and retrieval | Vector RAG vs Hybrid GraphRAG; grounded answer accuracy |
| ADR-004 | Agent orchestration | LangGraph vs LlamaIndex Workflows; checkpoint, loops, failure recovery |
| ADR-005 | Local LLM and serving | vLLM vs SGLang vs TGI; memory, quantization, KV-cache, p95 |
| ADR-006 | Storage | Neo4j + Qdrant + Postgres vs consolidated alternatives; consistency and cost |
| ADR-007 | Authorization/guardrails | RBAC, ABAC, policy engine; security leakage tests |
| ADR-008 | Observability and evaluation | OTel + Prometheus/Grafana; tracing and quality eval |
| ADR-009 | Offline deployment, capacity and TCO | Compose vs Kubernetes; CPU/GPU, scale, maintenance |

## Требуемая структура каждого ADR
Context → Decision drivers → Alternatives → Trade-off comparison → Evidence → Decision → Consequences → Acceptance criteria → Status.

Не утверждать технологическое превосходство без сравнимых экспериментов.