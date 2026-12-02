# ADD-001 — Architecture Baseline v0.1

**Статус:** предварительные схемы, не развёрнутая инфраструктура.

## C4 L1 — Context
```mermaid
flowchart LR
  U[Корпоративный пользователь] --> AI[ALINA GraphRAG Platform]
  E[ИБ-эксперт] --> AI
  ADMIN[Администратор] --> AI
  ERP[ERP / CRM / СЭД — будущие адаптеры] -. разрешённые данные .-> AI
  AI --> REPORT[Черновик справки с источниками]
```

## C4 L2 — Containers / Control and Data Plane
```mermaid
flowchart LR
  UI[Frontend] --> API[API Gateway / Auth]
  API --> O[LangGraph Orchestrator — Control Plane]
  O --> P[Policy Enforcement]
  P --> L[Local LLM Serving]
  P --> KG[(Neo4j)]
  P --> V[(Qdrant)]
  P --> M[(PostgreSQL)]
  P --> DOC[(Document Store)]
  O --> OBS[OpenTelemetry]
```

## C4 L3 — Agent components
```mermaid
flowchart LR
  Intake --> Guard[Input Guardrails] --> Planner
  Planner <--> State[Checkpoint / State]
  Planner --> AuthorizedRetriever
  AuthorizedRetriever --> EvidenceValidator
  Planner --> ToolRegistry
  EvidenceValidator --> OutputGuard
  OutputGuard --> HumanReview
```

## C4 L4 — Code-level contracts (пока эскиз)
- `AgentState`: request_id, principal_id, claims, evidence_ids, tool_results, remaining_budget, errors.
- `PolicyDecisionPoint.authorize(principal, resource, action, context)`.
- `AuthorizedGraphRetriever.search(principal, query, version_context)`.
- `EvidenceValidator.validate(claims, evidence)`.

## Deployment Diagram (logical)
```mermaid
flowchart TB
  subgraph DMZ
    RP[Reverse Proxy / WAF]
  end
  subgraph INTERNAL
    API[FastAPI Gateway]
    O[Agent Orchestrator]
    SEC[Vault / Secrets]
    TEL[OTel]
  end
  subgraph DATA
    PG[(PostgreSQL)]
    Q[(Qdrant)]
    N[(Neo4j)]
    FS[(Original Documents)]
  end
  subgraph GPU
    L[Local LLM / Embeddings]
  end
  RP --> API --> O
  O --> SEC & TEL & PG & Q & N & FS & L
```
Load-balancing, локальные registry, сетевые ACL и размещение GPU требуют уточнения в v0.2.

## Sequence Diagram
```mermaid
sequenceDiagram
 actor U as User
 participant G as Gateway
 participant P as Policy
 participant A as LangGraph
 participant R as GraphRAG
 participant L as Local LLM
 U->>G: Question + identity
 G->>P: Validate access
 P-->>G: Decision
 G->>A: Authorized request
 A->>R: Retrieve with identity and scope
 R->>P: Check document, chunk, node, edge ACL
 P-->>R: Allow / Deny
 R-->>A: Authorized evidence
 A->>L: Reason over evidence
 L-->>A: Draft / tool intent
 A->>P: Verify tool and output permissions
 P-->>A: Decision
 A-->>G: Verified draft with references
 G-->>U: Response / refusal
```

## DFD — data and trust boundaries
```mermaid
flowchart LR
  SRC[Untrusted input] --> QC[Quarantine / validation]
  QC --> ING[OCR + extraction]
  ING --> DOC[Versioned document store]
  ING --> KG[KG and vector index]
  USER[Authenticated user] --> PEP[Policy checks]
  PEP --> RET[Authorized GraphRAG]
  KG --> RET
  RET --> OUT[Evidence-bound output guard]
  OUT --> USER
```

## ER — metadata model
```mermaid
erDiagram
  USER ||--o{ SESSION : starts
  USER ||--o{ ACCESS_GRANT : receives
  RESOURCE ||--o{ ACCESS_GRANT : protects
  DOCUMENT ||--o{ CHUNK : contains
  DOCUMENT ||--o{ DOCUMENT_VERSION : versions
  CHUNK ||--o{ EMBEDDING_REF : indexed
  CHUNK ||--o{ GRAPH_EVIDENCE_REF : supports
  SESSION ||--o{ AUDIT_EVENT : records
```

**Критичный инвариант:** поиск и вывод могут использовать лишь разрешённые фрагменты и связи; модель не является источником решения об авторизации.