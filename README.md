---
title: MaterialMind
emoji: "🧪"
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# MaterialMind

<img src="assets/logo.svg" alt="MaterialMind logo" width="64" />

MaterialMind helps concrete laboratory teams compare candidate formulations before running physical tests. It estimates compressive strength at selected curing ages, shows a calibrated interval, and explains how tree decisions contribute to the prediction.

## Capabilities

- Enter a formulation, import a single-row CSV or open a measured training example.
- Compare a candidate to a pinned mixture and export the estimates.
- See strength across curing ages, exact-match measured observations and range warnings.
- Attribute the prediction to individual forest splits, inspect single-input changes and search a small curated set of scientific notes with citations.

## Architecture and workflow

```mermaid
flowchart LR
    Data[UCI workbook] --> Prep[Tidy measurements and split by formulation]
    Prep --> Forest[Extra Trees + grouped calibration]
    Query[Browser mix editor] --> API[FastAPI]
    API --> Forest
    Forest --> Evidence[Estimate, interval, feature contributions and age curve]
    Query --> Sources[TF-IDF literature notes]
```

```mermaid
flowchart TD
    Mix[Enter or import a mix] --> Check{Input within supported physical bounds?}
    Check -->|Yes| Score[Predict candidate and optionally compare pinned sample]
    Check -->|No| Error[Correct reported inputs]
    Score --> Review[Inspect interval, age curve and contributions]
    Review --> Export[Export or look up cited references]
```

React, TypeScript and Vite implement the composition editor. FastAPI delivers same-origin inference and retrieval. Pandas builds mixture descriptors and scikit-learn fits an Extra Trees model, computes grouped split-conformal bounds and ranks scientific notes by TF-IDF.

## Data source

[Concrete Compressive Strength](https://doi.org/10.24432/C5PK67), I-Cheng Yeh, UCI Machine Learning Repository. License [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The bundled CSV preserves the experimental workbook's 1,030 strength measurements and changes the headings and format. Exact duplicated rows are removed before training. All ingredients are in kg/m³ and age is in days. Run `python tools/fetch_data.py` to regenerate it.

## Local install and API

Requires Python 3.12 and Node.js 24. Create and activate a virtual environment, then run:

```sh
python -m pip install -r requirements-dev.txt
npm --prefix web ci
npm --prefix web run build
python -m uvicorn material.main:app --host 127.0.0.1 --port 3001
```

Visit `http://127.0.0.1:3001`. For Vite development mode run the API on port 3011. The production Docker image serves both frontend and API on port 7860 by default.

```sh
docker build -t materialmind .
docker run --rm -p 127.0.0.1:7860:7860 materialmind
```

Open `/docs` for OpenAPI. `GET /api/sample` returns measured examples, `GET /api/benchmark` returns held-out metrics, and `POST /api/predict` accepts up to four candidate mixes. `GET /api/references?q=curing` retrieves ranked citations. `GET /api/health` is the health check.

## Screenshots

![MaterialMind mix editor and prediction](docs/screenshots/workspace.png)

[Overview screenshot](docs/screenshots/overview.png) · [Mobile screenshot](docs/screenshots/mobile.png)

## Method, results and limitations

Formulations are grouped by the seven ingredient masses across ages, separating the fit, calibration and test splits. The Extra Trees model scored **4.184 MPa MAE** against a **12.380 MPa** train-median baseline on 158 held-out measurements and 86 formulations. Formulation-level empirical interval coverage was **90.7%**. Data come from curated experiments, so uses outside similar conditions require a new evaluation.

The age curve describes the model and can be nonmonotonic. Curing history, cement chemistry and local production conditions are not included. Feature contributions describe tree predictions. MaterialMind supports experimental planning and does not certify concrete strength.

Uploads remain in memory. Prediction accepts bounded JSON payloads and uses a fixed bundled corpus and model pipeline. A horizontally scaled deployment would need shared edge limits. Future work includes leave-source-out generalization, calibration by material family and a broader scientific index.

## Public deployment

Public URL pending GitHub publication and hosting authorization. See [deployment](docs/DEPLOYMENT.md), [evaluation](docs/EVALUATION.md), [methodology](docs/METHODOLOGY.md), [architecture](docs/ARCHITECTURE.md), and [originality and references](docs/ORIGINALITY_AUDIT.md).
