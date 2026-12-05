# AllowGuide

Stem cell donor matching and coordination dashboard. Hackathon Code Relay 5.0, "AI for Bharat".

> **All data is synthetic.** No real patients or donors. This is decision **support**:
> doctors make the final call. The sign-in screen is a demo and protects nothing.

## What it does

- **HLA matching:** compares A, B, C, DRB1 and DQB1 (10 alleles) with clear rules.
- **Availability prediction:** XGBoost estimates whether a donor will go ahead; SHAP explains why.
- **Ranking:** HLA match first, then availability and secondary factors. Donors over 50 are left out.
- **Triage:** rule-based urgency score.
- **Case board:** Match Found → Donor Contacted → Confirmatory Typing → Medical Workup → Collection Scheduled → Transplanted.
- **Donor help:** chatbot using the documents in `rag/docs`. Answers from them show a source. Other questions get a general AI answer with **no** source.
- **Accessibility:** English, Hindi, Tamil, Telugu, Malayalam; larger text; high contrast; read aloud.

## Architecture

```mermaid
flowchart LR
  U[Hospital staff] --> W[React screens]
  W -->|/api| A[FastAPI backend]
  A --> R[Rules: HLA match, ranking, triage]
  A --> M[XGBoost model + SHAP]
  A --> D[(SQLite: donors, patients, centres, cases)]
  A --> C[Chatbot]
  C --> V[(ChromaDB passages)]
  F[rag/docs FAQs] --> V
  C -->|question + passages| G[Google Gemini]
```

## Judging pillars

We address four: Privacy & Consent, Inclusive Access, Auditability & Human Oversight, and Scale & Operations.
User journey: Match Found → Donor Contacted → **consent** → Confirmatory Typing → Medical Workup → Collection → Transplant.

### 1. Privacy & Consent
- **Where:** after the first call, before any sample or health check. The server refuses to move on without a recorded yes.
- **How:** staff and donor read the consent screen together (what is used, why, who sees it). Withdrawal at any time before completion stops the case, hides contact details and removes the donor from suggestions.
- **Who sees what:** contact details only while a case is active. The *Privacy and consent* page lists the data collected.
- **Why it fails without it:** donors would be tested without agreeing, could not back out, and would stop trusting the registry.
- **Not done:** real accounts and role-based access. Every signed-in user sees every case. The first call assumes the donor agreed to be contacted when registering.

### 2. Inclusive Access
- **Where:** the consent step (assisted mode) and every staff screen.
- **How:** staff sit with the donor, choose English, Hindi, Tamil, Telugu or Malayalam, and play it aloud, so reading is not required. Larger text, high contrast and dark mode.
- **Why it fails without it:** a donor who cannot read the language cannot give informed consent.
- **Not done:** native-speaker review of translations; read aloud depends on voices installed on the device; no donor self-service.

### 3. Auditability & Human Oversight
- **Where:** every case change.
- **How:** each case shows its history (what, when, staff ID). The app only suggests; staff start contact and advance each step. Extra confirmation before marking a transplant or withdrawing consent.
- **Why it fails without it:** nobody could explain why a donor was approached or who moved the case.
- **Not done:** staff IDs are not verified, the log is not tamper-proof, and donors have no status view of their own.

### 4. Scale & Operations
- **Where:** running the service for a hospital.
- **Why it fails without it:** a coordinator waiting on a slow or sleeping server delays an urgent patient.

**Measured** (a laptop, one server process, 10 requests at once, synthetic data of 10,000 donors):

| Request | Median | 95th percentile |
|---|---|---|
| Patient list | 0.13 s | 0.23 s |
| Donor ranking | 1.5 s | 1.9 s |
| Case board | 3.9 s | 5.3 s |

Memory was about 343 MB after one chat. A free Render instance has far less CPU, so it will be slower.

**Planning assumptions (not measured):** one city starts with about 10 coordinators, at most 10 using it at the same time on a busy day.

**Running cost (estimate, check current prices):** demo: free tiers. Pilot: an always-on small server, roughly US$7 or more per month, plus a database, backups and Gemini usage.

**First-city plan: Chennai**
1. Weeks 1–4: one transplant hospital, synthetic data, collect coordinator feedback, review translations.
2. Weeks 5–8: add real accounts, access by role, PostgreSQL, backups; speed up the case board.
3. Weeks 9–12: privacy, ethics and legal review. Real data only after approval.
4. Later: add the testing lab and collection center, then a second hospital.

## Run on your computer

Needs Python 3.12 and Node.js 22 or newer. In PowerShell, from this folder:

```powershell
py -3.12 -m venv .venv
```
```powershell
.venv\Scripts\pip install -r requirements.txt
```
```powershell
Copy-Item .env.example .env
```

Put your Gemini key in `.env` (only the chatbot needs it). Then start the app:

```powershell
.venv\Scripts\python -m uvicorn backend.main:app --port 8000
```

Open http://localhost:8000.

**After changing screens** (`frontend/src`), rebuild and commit `frontend/dist`:

```powershell
npm --prefix frontend install
```
```powershell
npm --prefix frontend run build
```

Tests: `.venv\Scripts\python -m pytest -q`. Retrain the model: `.venv\Scripts\python ml\train_model.py`.

## Host on Render

1. Push this folder to a **private** GitHub repository.
2. In Render: **New → Web Service**, then choose the repository.
3. Settings:

| Setting | Value |
|---|---|
| Language | Python 3 |
| Build command | `pip install -r requirements.txt` |
| Start command | `uvicorn backend.main:app --host 0.0.0.0 --port $PORT` |
| Environment variable | `GEMINI_API_KEY` = your key |

The Python version comes from `.python-version`. The screens are already built in `frontend/dist`.

On a free instance the app sleeps when idle, and cases you create are lost on restart.
Anyone with the link can sign in, change demo cases and use your chatbot quota.

## Model results (synthetic data)

| | XGBoost | Random Forest (baseline) |
|---|---|---|
| Accuracy | 0.774 | 0.781 |
| F1 | 0.802 | 0.808 |
| ROC-AUC | 0.854 | 0.853 |

Always guessing the commonest answer scores 0.546. The two models are effectively tied.
These numbers only show the model recovering the rule that generated the data;
they say nothing about real donors.

## Limitations

- Ranking weights and triage points are illustrative, not clinically validated.
- No real accounts or access control.
- General chatbot answers can be wrong and have no source.
- Contact details are fake. Translations need checking by native readers.
- FAQ text in `rag/docs` belongs to DATRI and NMDP; see `rag/docs_README.md`.

## Demo script (about 5 minutes)

1. **Open the app.** "All data here is synthetic, and doctors make the final decision."
2. **Sign in** with Chennai, `DOC-001`, `demo123`. "This sign-in is a demo, not real security."
3. **Patients.** "The most urgent patient is first, using a transparent points rule."
4. **Open a patient.** "These are the patient's ten alleles. Each donor lines up below: solid means a match, dashed means different."
5. **Why this donor?** "Availability is predicted by a model, and these are its reasons."
6. **Case board.** Open a case, mark the donor contacted, then **Ask for consent**: switch language and read aloud. Answer yes, then show **History of this case**. Withdraw consent on another case to show it stops.
7. **Insights.** Show matches and dropout patterns.
8. **Donor help.** Ask "Who can donate stem cells?" and point to the source. Ask again in Hindi or Tamil.
9. **Settings.** Switch language and turn on high contrast.
10. **Model report.** Compare with the baseline and state the limitation.

### Likely questions

- **Is the data real?** No, it is generated.
- **Does the AI choose the donor?** No. HLA rules order donors first; the model only helps order equal matches.
- **Can the chatbot be wrong?** Yes, especially answers without a source.
- **What would production need?** Real registry data, clinical validation, authentication, access control and privacy compliance.
