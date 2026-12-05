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
6. **Case board.** Open a case and move it one step. "It suggests the nearest centre with a free slot."
7. **Insights.** Show matches and dropout patterns.
8. **Donor help.** Ask "Who can donate stem cells?" and point to the source. Ask again in Hindi or Tamil.
9. **Settings.** Switch language and turn on high contrast.
10. **Model report.** Compare with the baseline and state the limitation.

### Likely questions

- **Is the data real?** No, it is generated.
- **Does the AI choose the donor?** No. HLA rules order donors first; the model only helps order equal matches.
- **Can the chatbot be wrong?** Yes, especially answers without a source.
- **What would production need?** Real registry data, clinical validation, authentication, access control and privacy compliance.
