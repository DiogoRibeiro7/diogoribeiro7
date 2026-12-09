# Diogo Ribeiro (@DiogoRibeiro7)

**Lead Data Scientist · Machine Learning Engineer · Applied Mathematician · Researcher**  
**Statistical Learning · ML Systems · Causal Inference · Time Series · Scientific Computing**  

20 years connecting mathematics, data science and software engineering to reliable decisions, working tools and measurable operational value.

<div align="center">
  <img src="assets/links/nav-home-active.svg" alt="Home (current page)" width="96" height="40" />
  <a href="https://github.com/DiogoRibeiro7/diogoribeiro7/blob/main/FEATURED.md"><img src="assets/links/nav-featured.svg" alt="Featured" width="116" height="40" /></a>
  <a href="https://github.com/DiogoRibeiro7/diogoribeiro7/blob/main/PROJECTS.md"><img src="assets/links/nav-projects.svg" alt="Projects" width="112" height="40" /></a>
  <a href="https://github.com/DiogoRibeiro7/diogoribeiro7/blob/main/METHODS.md"><img src="assets/links/nav-methods.svg" alt="Methods" width="112" height="40" /></a>
  <a href="https://github.com/DiogoRibeiro7/diogoribeiro7/blob/main/RESEARCH.md"><img src="assets/links/nav-research.svg" alt="Research" width="120" height="40" /></a>
  <a href="https://github.com/DiogoRibeiro7/diogoribeiro7/blob/main/STATISTICS.md"><img src="assets/links/nav-evidence.svg" alt="Evidence" width="120" height="40" /></a>
</div>

I work at **senior, lead and principal level**, where statistical reasoning, engineering quality and decisions under uncertainty matter. I work remotely.

## Start Here

| What you want to review | Where to start |
| :-- | :-- |
| A short cross-section of my work | **[Featured](FEATURED.md)** — 12 curated projects with evidence to inspect |
| How I turn a problem into a method and outcome | **[Case Studies](CASE_STUDIES.md)** — constraints, design choices and results |
| How the systems are built and validated | **[ML Systems](SYSTEMS.md)** — architecture, serving boundaries and source-code evidence |
| Statistical reasoning and active research | **[Methods](METHODS.md)** · **[Research](RESEARCH.md)** |

Browse further: [Projects](PROJECTS.md) · [Outputs](OUTPUTS.md) · [PyPI](PYPI.md) · [Rust](RUST.md) · [Teaching](TEACHING.md). [Statistics](STATISTICS.md) explains the evidence and its limits; [Portfolio Policy](PORTFOLIO_POLICY.md) defines what is included.

For roles or collaboration: **[email me](mailto:dfr@esmad.ipp.pt)** or connect on **[LinkedIn](https://www.linkedin.com/in/diogo-ribeiro-9094604a/)**.

## Results from Professional Delivery

Industrial manufacturing: production management, demand planning, materials, warehousing, logistics and customer service.

**Reported outcomes:** **12%** better forecast accuracy · **40%** fewer inventory days · about **€500K** less inventory value · **25%** less obsolete inventory · **18%** lower logistics costs · **30%** lower analytics processing time · **80%** lower reporting costs.

**The work:**

- Statistical and predictive demand models for 60 products and 80 international customers, informing capacity planning, production scheduling, material requirements and customer-order responses.
- Tools for stock coverage, delivery lead times, forecast-versus-actual demand and logistics costs, supporting purchasing, replenishment, warehousing and dispatch; reporting and data management moved from spreadsheets to SQL.
- Deterministic and stochastic heat-transfer models (including partial differential equations) of thermal behaviour during cork disinfection, to understand process variability and its implications for production conditions and quality assurance.

These are historical industry results. The commercial data and baselines are not published here, and they are not measured results of the public repositories. Earlier work in health technology (behavioural sensing, wireless-signal inference, time series, decision support) is proprietary in part; the public projects show related methods without reproducing employer systems.

## Selected Work

What was built and what it makes possible. These are public projects, not independently measured commercial outcomes.

| Project | Problem | Mathematics | Tool and contribution |
| :-- | :-- | :-- | :-- |
| **[Feedback intelligence agent](https://github.com/DiogoRibeiro7/feedback-intelligence-agent)** | Customer feedback is difficult to search and interpret reliably. | Retrieval relevance, grounded-answer evaluation, quality and failure criteria. | A guarded RAG service with FastAPI and observability, enabling answers to be inspected against retrieved evidence. |
| **[Clinic forecasting platform](https://github.com/DiogoRibeiro7/clinic-forecasting-platform)** | Uncertain healthcare demand must inform staffing. | Rolling-origin evaluation, probabilistic forecasts, conformal intervals and resource constraints. | A forecasting and staffing-optimisation platform that connects uncertainty to operational decisions. |
| **[Lisbon spatial dynamics](https://github.com/DiogoRibeiro7/lisbon-spatial-dynamics)** | Housing-value changes and local-accommodation pressure may be confounded by geography. | Spatial autocorrelation, robust regression and influence sensitivity. | An official-data analysis pipeline that exposes associations and their limits without claiming causality. |
| **[Population resemblance](https://github.com/DiogoRibeiro7/population-resemblance)** | Population shift can be mistaken for predictive-model failure. | Distribution comparison, sample-size-aware thresholds and Monte Carlo calibration. | A statistical monitoring toolkit that separates evidence of drift from claims about model performance. |
| **[DataConsistencyChecker](https://github.com/DiogoRibeiro7/DataConsistencyChecker)** | Data-quality failures need explanations rather than opaque scores. | Pattern consistency, mixed-type constraints and interpretable anomaly evidence. | A consistency-checking library that links unusual records to violated expectations. |
| **[genSurvPy](https://github.com/DiogoRibeiro7/genSurvPy)** | Survival estimators require validation against controlled ground truth. | Event-history simulation, censoring and multistate processes. | A simulation library for reproducible method comparisons with known generating mechanisms. |
| **[ChangePointLab](https://github.com/DiogoRibeiro7/ChangePointLab)** | Structural changes in time series require distinct detection assumptions. | Bayesian, kernel, state-space, offline and online changepoint methods. | A unified toolkit for comparing detection approaches through a shared interface. |
| **[PINNLab](https://github.com/DiogoRibeiro7/pinn)** | Scientific model approximations must respect differential-equation constraints. | PDE residuals, boundary conditions and physics-informed optimisation. | A PyTorch framework for evaluating neural approaches to forward and inverse PDE problems. |

More in [Featured](FEATURED.md) and [Case Studies](CASE_STUDIES.md).

## Portfolio Snapshot

<!-- readme:portfolio-snapshot:start -->
| Evidence | Current scope |
| :-- | --: |
| Manifest-backed public projects | **43** |
| Substantial outputs | **39** |
| Published PyPI packages | **11** |
| Case studies | **16 across 14 domains** |
| Real-data / empirical projects | **25 / 43 (58%)** |
| Curated flagship repositories | **12** |
<!-- readme:portfolio-snapshot:end -->

These figures are generated from the same canonical portfolio data used by [Statistics](STATISTICS.md).

## Current Focus

- **Failure-aware behavioural sensing** — separating sensor failure, missing evidence, occupancy ambiguity, and genuine behavioural change before an alert is allowed to mean anything. The public programme lives in [behavioral-sensing-research](https://github.com/DiogoRibeiro7/behavioral-sensing-research).
- **Forecast → decision systems** — probabilistic forecasts evaluated by downstream decisions, constraints, and operating cost rather than forecasting metrics alone.
- **Causal inference and econometrics** — identification, counterfactual construction, synthetic control, difference-in-differences, treatment-effect estimation, and reproducible policy analysis.
- **Statistical monitoring and change detection** — population drift, changepoints, calibration, and the distinction between data-quality failures and real distributional change.
- **Research data infrastructure** — provenance, metadata validation, integrity checks, and reproducible dataset registries in [data](https://github.com/DiogoRibeiro7/data).
- **Research and teaching infrastructure** — reusable LaTeX/Beamer material in [academic-presentations](https://github.com/DiogoRibeiro7/academic-presentations), alongside open-source tooling across GitHub and [GitLab](https://gitlab.com/DiogoRibeiro7).

→ More active research threads on **[Research](RESEARCH.md#current-focus)**.

---

## How I Work

My work spans statistical modelling, machine learning engineering, causal inference, optimisation, scientific computing, data engineering and applied AI. Across research prototypes and operational systems, the common discipline is to:

- **Define the question and decision first.** Specify the estimand, constraints, assumptions and consequences of a wrong decision before choosing an algorithm.
- **Earn model complexity through evidence.** Start from mathematical and statistical baselines; compare alternatives using validation that respects time, grouping, censoring and other data-generating structure.
- **Make uncertainty and failure explicit.** Evaluate calibration, missing evidence, drift, leakage, abstention and operating thresholds, not only aggregate scores.
- **Keep the result inspectable.** Use tests, provenance, frozen configurations and reproducible outputs, with enough detail to examine the claim and its limitations.

The detailed reasoning, methods and supporting projects are in [Methods](METHODS.md) and [Case Studies](CASE_STUDIES.md).

## About

Invited Assistant Professor at the **Faculty of Media Arts and Design, Technical University of Porto (FMAD–UTP)**. I have led data-science work in health technology, including sensor-based behavioural analysis, time-series modelling and decision-support systems, and I also collaborate on research, technical mentoring and open-source scientific software.

For roles or collaboration, a short note describing the problem, constraints and expected outcome is the best starting point. Longer-form writing lives on my **[website](https://diogoribeiro7.github.io)** and **[Medium](https://medium.com/@diogo-ribeiro-1975)**.

<div align="center">
  <a href="mailto:dfr@esmad.ipp.pt">
    <img src="assets/links/email.svg" alt="Email Diogo Ribeiro" width="120" height="40" />
  </a>
  <a href="https://www.linkedin.com/in/diogo-ribeiro-9094604a/">
    <img src="assets/links/linkedin.svg" alt="LinkedIn profile" width="118" height="40" />
  </a>
  <a href="https://diogoribeiro7.github.io">
    <img src="assets/links/website.svg" alt="Personal website" width="118" height="40" />
  </a>
  <a href="https://medium.com/@diogo-ribeiro-1975">
    <img src="assets/links/medium.svg" alt="Medium writing profile" width="104" height="40" />
  </a>
  <a href="https://orcid.org/0009-0001-2022-7072">
    <img src="assets/links/orcid.svg" alt="ORCID researcher profile" width="104" height="40" />
  </a>
  <a href="https://gitlab.com/DiogoRibeiro7">
    <img src="assets/links/gitlab.svg" alt="GitLab profile" width="104" height="40" />
  </a>
</div>
