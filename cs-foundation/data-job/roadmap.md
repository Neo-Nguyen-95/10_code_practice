# Market demand

**Snapshot: December 2026.** Built from senior data / AI job postings at Techcombank, FPT Software, VPBank (Cake), VietinBank, ACB and Shinhan Bank Vietnam, plus ITviec's salary report. Postings change often, so re-check the live listings before applying (links at the bottom).

## What senior roles ask for

| Role (example postings) | Experience asked | Stack that keeps coming up |
|---|---|---|
| **Senior Data Engineer, Techcombank** | 5–7+ years in data / software engineering | Python, SQL, (Java/Scala); Spark, Kafka, Flink, Hadoop; ETL pipelines; data warehouse + data lake; **dimensional modeling**; system architecture; Power BI/Tableau a plus |
| **Senior Data Engineer, FPT Software** | 3–4+ years | SQL, ETL, data warehousing; **GCP**: BigQuery, Dataflow, Dataproc, Pub/Sub, Cloud Storage; dbt; Spark/Kafka; Git + CI/CD; governance; **strong English** (some roles: IELTS 6.0+). Titles say "up to 70–75M" (VND / month) |
| **(Senior) AI Engineer, banks** (Cake by VPBank, VietinBank, ACB, Shinhan) | 2–4 years AI/GenAI; expert roles 10 years incl. 3 on LLM systems | Python; **LLM + RAG**; LangChain / LlamaIndex; vector DBs (Qdrant, Milvus, pgvector); Docker + APIs; **taking a POC to production**; senior roles add PyTorch, Hugging Face, LoRA fine-tuning, vLLM serving; banking / fintech experience a plus |
| **Data Analyst / BI** (banks) | 2–5 years | Advanced SQL, Power BI / Tableau, Python, statistics, business sense in banking products |

## Skills ranked by demand

**Must** = in almost every senior posting. **Common** = in many. **Plus** = it sets you apart. The last column shows where my learning path already teaches it, and the gap I need to close.

| Skill | Demand | Where I learn it | Gap to close |
|---|---|---|---|
| Advanced SQL (CTEs, window functions, tuning) | Must | Phase 2 (W2–W4) | Live-coding speed for interviews |
| Python for data (pandas, scripts, tests) | Must | Phase 0–1, daily DA work | Packaging + tests in a public repo |
| Data modeling: dimensional / Kimball, SCD | Must | Phase 5 (W6–W7) | **Pull forward** for Milestone 1 |
| ETL / ELT pipelines, data warehouse, data lake | Must | Phase 5 | Banking-domain example project |
| Git, CI/CD, code review | Must | Phase 0, Phase 4 (W3) | — |
| English (CV, interviews, docs) | Must | — | **Not in the plan**: IELTS-level practice |
| Spark (batch, tuning) | Common | Phase 5 (W10–W11) | — |
| Kafka / streaming | Common | Phase 5 (W12) | — |
| Airflow orchestration | Common | Phase 5 (W5) | — |
| dbt (analytics engineering) | Common | Phase 5 (W8) | **Pull forward** for Milestone 1 |
| Cloud: AWS | Common | Phase 4 | — |
| Cloud: **GCP** (BigQuery, Dataflow, Pub/Sub) | Common at FPT | — | **Not in the plan**: GCP skill badges + an "AWS ↔ GCP" sheet |
| BI: Power BI / Tableau | Common (banks) | Daily DA work | A public dashboard + a certificate |
| Data quality, governance, PII | Common | Phase 5 (W9, W14) | — |
| Statistics, A/B testing | Common (DA/DS) | Phase 6 (W1–W3) | — |
| LLM apps: RAG, vector DB, evals, agents | Must for AI roles | Phase 7 | Banking / Vietnamese-language example |
| Serving: FastAPI + Docker | Must for AI roles | Phase 3–4 | — |
| Fine-tuning (LoRA), PyTorch, Hugging Face | Plus (senior AI) | Phase 7 (W1–W3, W10) | Hands-on LoRA run |
| **Banking domain**: customer 360, credit risk, fraud / AML, regulatory reporting | Plus, and a real edge at banks | — | **Not in the plan**: projects below use bank data |
| Java / Scala, Flink, Hadoop | Plus (Techcombank) | — | Read-level only; skip unless a role needs it |

## Salary (ITviec 2025–2026 report, VND / month, median)

| Role | All levels | By experience |
|---|---|---|
| Data Engineer | ~41.3M | ~56.9M at 3–4 years |
| Data Analyst / Data Scientist / BI | — | ~24M at 1–2 years · ~40–43M from 3 to 8 years |

**What this means for me:**
- Analyst pay flattens around 40–45M. Engineering roles (DE, then AI on data) are where senior pay keeps growing, so the DE + AI direction is right.
- Big employers filter on **SQL, modeling, pipelines, cloud and English** before anything else. These come first in the roadmap.
- At a bank, **domain knowledge plus a project on bank-like data** beats one more generic tool. Every project in the roadmap uses banking data.
- Data/AI/ML postings grew fast in 2026 (ITviec: about +97% year over year in Q1-2026), but they rise and fall by quarter. Apply in windows and keep the portfolio ready.

## Sources

- [ITviec: Vietnam IT Salary & Recruitment Market Report 2025–2026](https://itviec.com/report/vietnam-it-salary-and-recruitment-market)
- [Techcombank careers](https://www.techcombankjobs.com/) · [FPT Software careers](https://career.fpt-software.com/) · [ITviec jobs](https://itviec.com/it-jobs) · [TopCV](https://www.topcv.vn/) · [LinkedIn Jobs Vietnam](https://www.linkedin.com/jobs/)
- Example postings: [Techcombank Senior Data Engineer](https://www.techcombankjobs.com/job/TP_-Ha-Noi-Senior-Data-Engineer-(40000063)/50060844/) · [FPT Senior Data Engineer (GCP)](https://career.fpt-software.com/jobs/senior-data-engineer-exp-gcp-up-to-70m) · [VietinBank AI Engineer (LLM, RAG)](https://itviec.com/it-jobs/ai-engineer-llm-python-docker-api-rag-vietinbank-0426) · [ACB AI Engineer Expert](http://www.acbjobs.com.vn/careers/job/54962)

# Roadmap

Three milestones. **Each one is a job I can apply for**, and each builds on the one before: Senior Data Analyst / Analytics Engineer → Data Engineer → AI Engineer on data.

**How it fits my learning path:** the phases still teach the theory. This roadmap adds a small **job track (~2 h/week)** for what the path doesn't cover or covers too late: English, banking domain, GCP, certificates, and portfolio projects on bank data. Every item says which phase it comes from. Tick an item when it's done **and** visible to an employer: on GitHub, LinkedIn or the CV.

## Stage 0: Job-ready basics (Dec 2026 → Feb 2027)

Do this while Phase 1 runs. It costs little and makes every later step count.

- [ ] Write a one-page **English CV** for "Senior Data Analyst / Analytics Engineer", with numbers in every bullet (rows, time saved, revenue, users) {#s0-cv}
- [ ] Update the **LinkedIn** headline, About and Skills to match the market-demand table; set "Open to work" (recruiters only) {#s0-linkedin}
- [ ] Create a **GitHub profile README** that links to each project as it ships {#s0-github}
- [ ] Turn 2 past analyst projects into short **case studies** (problem → data → method → result → impact), anonymised {#s0-case-studies}
- [ ] **English:** take a free practice IELTS test to get a baseline; target 6.5. Then 30 min a day: one tech article read aloud, plus explaining one SQL query in English {#s0-english}
- [ ] Banking basics: write a one-page glossary of products and metrics (CASA, NIM, NPL, LTV, churn, cross-sell, credit score, AML) {#s0-banking-glossary}
- [ ] Save searches and alerts for target roles on ITviec, TopCV and LinkedIn; list 15 target companies (banks + FPT + tech firms) {#s0-target-list}

## Milestone 1: Senior Data Analyst / Analytics Engineer (apply from ~Sep 2027)

**Why first:** it builds on my 3 years of analysis, and banks hire for it all the time. Analytics engineering (SQL + modeling + dbt) is also the bridge into data engineering.

**Skills**
- [ ] Advanced SQL: CTEs, window functions, recursive queries, `EXPLAIN ANALYZE` (Phase 2, W2–W4) {#m1-sql}
- [ ] SQL interview speed: 50 medium problems (LeetCode / DataLemur / StrataScratch), each under 15 minutes {#m1-sql-drills}
- [ ] Dimensional modeling: facts, dimensions, grain, SCD type 2. **Pulled forward** from Phase 5 W6–W7 (Kimball ch. 1–5) {#m1-kimball}
- [ ] dbt: models, refs, tests, docs, incremental. **Pulled forward** from Phase 5 W8 {#m1-dbt}
- [ ] Power BI: data model (star schema), DAX measures, row-level security, a published report {#m1-powerbi}
- [ ] Statistics for analysts: confidence intervals, A/B tests, sample size (a light version of Phase 6 W1–W3) {#m1-stats}

**Project: Bank Customer 360 & credit-risk mart**
Public data: the anonymised Czech bank dataset (the "Berka" / PKDD'99 financial dataset: 8 tables, about 1M rows of clients, accounts, transactions, loans and cards). Download: [relational.fel.cvut.cz/dataset/Financial](https://relational.fel.cvut.cz/dataset/Financial) (public read-only database, export to CSV).

- [ ] Load the raw tables into Postgres (or DuckDB) with a repeatable Python script {#m1-p-load}
  Reuse the Docker Postgres setup from the `database/` folder.
- [ ] Design a star schema: `fct_transactions`, `fct_loans`, `dim_client` (SCD2), `dim_account`, `dim_date`, `dim_district`. Draw the bus matrix {#m1-p-model}
- [ ] Build it in dbt: staging → intermediate → marts, with `unique` / `not_null` / `relationships` tests and generated docs {#m1-p-dbt}
- [ ] Analysis: customer segments (RFM), loan default rate by segment and region, early-warning signals for bad loans {#m1-p-analysis}
- [ ] Power BI dashboard (Customer 360 + Credit risk pages) with screenshots in the README {#m1-p-dashboard}
- [ ] Write-up in English: business questions, model diagram, 3 findings, and what I'd do next {#m1-p-writeup}

**Free certificates**
- [ ] Kaggle Learn: Intro to SQL + Advanced SQL (free certificate of completion per course; Pandas and Data Visualization are optional extras) {#m1-c-kaggle-sql}
  https://www.kaggle.com/learn
- [ ] dbt Learn: dbt Fundamentals (free course; free badge after the final quiz) {#m1-c-dbt}
  https://learn.getdbt.com/
- [ ] IBM SkillsBuild: Data Fundamentals badge (free, Credly digital badge) {#m1-c-ibm}
  https://skillsbuild.org/
- [ ] Snowflake Hands-On Essentials: Badge 1, Data Warehousing (free; labs run in a free trial account and are graded automatically) {#m1-c-snowflake}
  https://learn.snowflake.com/en/pages/hands-on-essentials-track
- [ ] Stretch (paid, ~USD 165, cheaper in Vietnam): Microsoft PL-300 Power BI Data Analyst. There is no free Power BI credential, and banks list Power BI often {#m1-c-pl300}
  https://learn.microsoft.com/en-us/credentials/certifications/data-analyst-associate/

**Apply when:** the project is public, the CV has 2 case studies plus this project, and I pass 3 timed SQL mock interviews.
- [ ] Apply to 10 Senior DA / Analytics Engineer / BI roles (banks first) and log every application {#m1-apply}

## Milestone 2: Data Engineer (apply from ~Feb 2028)

**Why:** this is the pay jump in the salary table, and it's the centre of my learning path (Phase 4 DevOps/AWS + Phase 5 data engineering). FPT roles want GCP, so I add a GCP layer on top of AWS.

**Skills**
- [ ] Docker, CI/CD with GitHub Actions, Linux basics (Phase 4 W1–W3) {#m2-docker-ci}
- [ ] AWS: IAM, S3, VPC, RDS, Terraform (Phase 4) {#m2-aws}
- [ ] Ingestion: batch, incremental, CDC (Phase 5 W3) {#m2-ingestion}
- [ ] Lake + open table formats: Parquet, partitioning, Iceberg / Delta (Phase 5 W4) {#m2-lake}
- [ ] Airflow: idempotent DAGs, retries, backfills (Phase 5 W5) {#m2-airflow}
- [ ] Spark: DataFrames, shuffles, skew, broadcast joins (Phase 5 W10–W11) {#m2-spark}
- [ ] Kafka and streaming: delivery guarantees, windows (Phase 5 W12) {#m2-kafka}
- [ ] Data quality, contracts, PII and governance (Phase 5 W9, W14) {#m2-quality}
- [ ] **GCP equivalents** (not in the plan): BigQuery, Cloud Storage, Dataflow, Pub/Sub, Dataproc. Write a one-page "AWS ↔ GCP" sheet {#m2-gcp}
- [ ] Data system design: explain one pipeline end to end in 10 minutes, with trade-offs (DDIA; Phase 8 W2) {#m2-design}

**Projects**
- [ ] Data Engineering Zoomcamp (DataTalksClub, free): join the **live cohort** and submit the final project for the certificate. Self-paced study gets no certificate. The 2027 cohort starts 18 Jan 2027; the Jan 2028 cohort lines up with the end of Phase 5 {#m2-p-zoomcamp}
  https://datatalks.club/courses/de-zoomcamp/2027
- [ ] **Real-time card-transaction fraud pipeline:** a generator produces card transactions → Kafka → Spark Structured Streaming (rules + simple features) → Iceberg on MinIO/S3 → dbt marts → alert table + dashboard {#m2-p-fraud}
  Use a public synthetic fraud dataset (e.g. PaySim on Kaggle) to seed realistic patterns.
- [ ] Batch version on **GCP free tier**: load the M1 Berka mart into BigQuery with an Airflow DAG; compare cost and design with the AWS version {#m2-p-gcp}
- [ ] QuizLab data platform (Phase 5 project track) stays the main capstone; link it from the CV {#m2-p-quizlab}

**Free certificates and badges**
- [ ] Databricks Academy: Databricks Fundamentals accreditation (free course + short quiz, badge valid ~2 years) {#m2-c-databricks}
  https://www.databricks.com/learn/training
- [ ] Snowflake Hands-On Essentials: Badge 5, Data Engineering (free) {#m2-c-snowflake-de}
  https://learn.snowflake.com/en/pages/hands-on-essentials-track
- [ ] Google Skills (formerly Cloud Skills Boost): "Build a Data Warehouse with BigQuery" skill badge. Labs use credits; the 35 free credits a month cover about one badge {#m2-c-gcp-badge}
  https://www.skills.google/
- [ ] AWS Skill Builder: free data-analytics / data-engineering courses and their free **knowledge badges** (80% on the assessment, issued on Credly) {#m2-c-aws}
  https://aws.amazon.com/training/badges/
- [ ] Stretch (paid): AWS Certified Data Engineer – Associate (USD 150) **or** Google Professional Data Engineer (USD 200, good for FPT GCP roles) **or** Databricks Certified Data Engineer Associate (USD 200). Pick the one my target employers use {#m2-c-paid}

**Apply when:** the fraud pipeline runs end to end from one command, I can whiteboard it, and the Zoomcamp project is submitted.
- [ ] Apply to 10 Data Engineer roles (FPT, banks, product companies) and log every application {#m2-apply}

## Milestone 3: AI Engineer on data (apply from ~Aug 2028)

**Why:** banks are hiring AI engineers for LLM / RAG products, and they want people who can ship to production. My edge is data: clean pipelines, evals and SQL.

**Skills**
- [ ] How LLMs work: embeddings, attention, transformers (Phase 7 W1–W3) {#m3-llm-basics}
- [ ] Prompting, structured output, tool use (Phase 7 W4, W8) {#m3-prompting}
- [ ] RAG: chunking, hybrid search, reranking, citations (Phase 7 W5–W6) {#m3-rag}
- [ ] Vector databases: pgvector, plus one of Qdrant / Milvus {#m3-vectordb}
- [ ] Evaluation: eval sets, metrics, LLM-as-judge (Phase 7 W7) {#m3-evals}
- [ ] Agents and guardrails; prompt injection and PII (Phase 7 W9, W12) {#m3-agents}
- [ ] Serving: FastAPI + Docker, caching, cost and latency (Phase 3, Phase 7 W11) {#m3-serving}
- [ ] Fine-tuning basics: a LoRA run with Hugging Face on a small open model (Phase 7 W10) {#m3-lora}

**Projects**
- [ ] **Vietnamese banking-policy assistant (RAG):** public bank product terms and fee schedules (PDF) → ingestion pipeline → pgvector → answers in Vietnamese **with citations**, plus a 50-question eval set and a score report {#m3-p-rag}
- [ ] **Text-to-SQL analytics agent** over the M1 bank mart: natural-language question → safe read-only SQL → chart + explanation, with an eval set of 30 questions and their correct answers. This is the DA → AI bridge {#m3-p-text2sql}
- [ ] Deploy one of them (Docker on AWS or GCP free tier) with logging of tokens, latency and cost per request {#m3-p-deploy}
- [ ] QuizLab AI tutor (Phase 7 project track); link it from the CV {#m3-p-quizlab}

**Free certificates**
- [ ] LLM Zoomcamp (DataTalksClub, free): join the **live cohort** (usually June to September; the 2028 dates are not announced yet) and submit the final project for the certificate {#m3-c-llm-zoomcamp}
  https://datatalks.club/courses/llm-zoomcamp/2026
- [ ] Hugging Face Agents course (free; certificate when the final agent passes the benchmark). The LLM course is good for learning but gives no certificate {#m3-c-hf}
  https://huggingface.co/learn/agents-course
- [ ] Anthropic Academy: a prompt-engineering / building-with-the-API course (free, certificate of completion) {#m3-c-anthropic}
  https://anthropic.skilljar.com/
- [ ] Databricks Academy: Generative AI Fundamentals accreditation (free badge) {#m3-c-databricks-genai}
  https://www.databricks.com/learn/training

**Apply when:** one AI project is deployed with an eval report I can walk through.
- [ ] Apply to 10 AI Engineer / GenAI roles (Cake, VPBank, VietinBank, ACB, Techcombank, FPT AI) and log every application {#m3-apply}

## Job hunt loop (repeat at every milestone)

- [ ] Tailor the CV to each posting: mirror its keywords and put the most relevant project first {#jh-cv-tailor}
- [ ] Prepare 6 STAR stories in English: conflict, failure, impact, leadership, ambiguity, a data-quality incident (Phase 8 W5) {#jh-star}
- [ ] SQL + Python live-coding mock: 3 sessions with a timer (Phase 8 W4) {#jh-mock-coding}
- [ ] Case study practice: "Why did card spending drop 10% last month?" (metric tree → hypotheses → queries → answer) {#jh-case}
- [ ] Data / AI system-design mock: design a pipeline or a RAG system in 45 minutes (Phase 8 W2–W3) {#jh-design}
- [ ] Network: 2 messages a week to data people at target companies; ask for a referral, not a job {#jh-network}
- [ ] Salary: know the ITviec band for the level before the HR call; ask for the range first; negotiate on gross VND plus 13th-month and bonus {#jh-salary}
