# Architecture

FastAPI loads the curated reference index and fits the numerical estimator from a fixed CSV at startup. The service runs model inference in sync workers with bounded concurrency. It has no mutable user corpus, file persistence or ability to execute commands from user entries. The typed composition and batch schemas are generated as OpenAPI.

```mermaid
sequenceDiagram
    participant W as Mix studio
    participant A as FastAPI
    participant M as Extra Trees
    W->>A: Candidate mixtures
    A->>A: Validate byte, batch and physical bounds
    A->>M: Composition descriptors and selected ages
    M-->>A: Prediction, residual interval and attribution
    A-->>W: Evidence
```

The browser parses one-row CSVs then sends bounded JSON. The production image runs as UID 1000. Source references are static curated notes, indexed in memory.
