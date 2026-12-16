# helldivers-ai-loadout
A web app that builds a complete Helldivers 2 loadout for a specific mission. Choose a playstyle and an enemy front, lock in the gear you need, and get a full build with a short explanation of why it works.

CPE 595 Applied Machine Learning, Stevens Institute of Technology.
Team: Thomas Kupferschmid, Marvin Mody, Jeffrey Kersh.

Helldivers 2 and its content belong to their respective owners. This is a student project and is not affiliated with Arrowhead Game Studios or Sony.

## The problem

Helldivers 2 has a huge number of weapons, armor passives, stratagems, and boosters, so the number of possible loadouts is enormous. Picking the right combination for a given enemy front and playstyle is hard, and players keep asking the same questions on Reddit and other forums. This app gives new and returning players a quick, consistent starting point and explains the reasoning, so they learn as they play.

## How it works

The app combines a curated game dataset with a pretrained language model. The AI is called through the Google Gemini API, and its answers are constrained and checked by our own code, so it cannot invent items.

```
React app  ->  FastAPI backend  ->  1. Retrieve  ->  2. Generate  ->  3. Validate  ->  loadout
```

1. **Retrieve** (`retrieve.py`): from the catalog, pick the items relevant to the request. Armor passives are filtered by armor class, the rest are scored by required gear, enemy front, and playstyle, and any item the user asked for is always kept.
2. **Generate** (`llm.py`): send those items and short enemy notes to Gemini, and ask for a loadout as JSON in a fixed shape, with a plain-language explanation.
3. **Validate** (`validate.py`): check the answer against the rules. Every name must exist in the candidate list, there must be four different stratagems, at most one may use the backpack slot, the armor passive must exist on the chosen armor class, and every required gear tag must be covered. If a check fails, the model gets one retry with the specific problems listed. If it still fails, the user sees a clear error.

### Gear tags

The dataset has no ready-made tags, so `data.py` derives the four used by the app's buttons from the catalog's own fields (traits, armor penetration, category, descriptions): **anti-tank**, **crowd control**, **mobility**, and **team utility**. These are heuristics. Edit `derive_tags()` in `backend/data.py` to tune them.

## Tech stack

| Part | Technology |
|---|---|
| Frontend | React 18, Vite |
| Backend | Python, FastAPI, Pydantic |
| AI | Google Gemini API (`gemini-3.8-flash`) through the `google-genai` SDK |
| Data | Enriched JSON catalog (see Data sources) |
| Tests | pytest |
| Hosting | TBD |

## Repository layout

```
.
├── README.md
├── frontend/                      # React app
│   ├── src/App.jsx                # the three screens
│   ├── src/api.js                 # backend call
│   ├── src/data.js                # options shown on screens 1 and 2
│   └── .env.example
├── backend/
│   ├── main.py                    # routes, rate limit, retry loop
│   ├── data.py                    # loads the catalog and derives gear 
│   ├── retrieve.py                # picks candidate items and enemy 
│   ├── llm.py                     # prompt and Gemini call
│   ├── validate.py                # rule checks on the model's answer
|   ├── test_validate.py           # offline tests
│   ├── schemas.py                 # request and response shapes
│   ├── requirements.txt
│   └── .env.example
└── data/
    ├── hd2_enriched_catalog.json  # items, stats, traits
    └── enemies.json               # short notes per enemy front
```

## Setup

You need:
* Python 3.11 or newer
* Node.js
* a free Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).

### 1. Backend

```
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn main:app --reload --port 8000
```


### 2. Frontend

In a second terminal:

```
cd frontend
cp .env.example .env
npm install
npm run dev
```

## Configuration

| File | Variable | Purpose |
|---|---|---|
| `backend/.env` | `GEMINI_API_KEY` | Your Gemini key. Keep it secret and never commit it. |
| `backend/.env` | `GEMINI_MODEL` | Model name (default `gemini-3.8-flash`). |
| `backend/.env` | `FRONTEND_ORIGIN` | Frontend address allowed through CORS. |
| `frontend/.env` | `VITE_API_URL` | Backend address. This value ends up in the browser, so never put a secret in it. |

## Using the app

1. **Mission:** pick a playstyle (swarm clearing, heavy targets, or balanced) and an enemy front (Terminids, Automatons, or Illuminate).
2. **Must-haves:** optionally choose an armor class, required gear, and a specific item to include.
3. **Loadout:** see the armor, weapons, throwable, booster, four stratagems, and the explanation. Regenerate, change your picks, or start over.

## Data sources

The catalog in `data/hd2_enriched_catalog.json` (data version `2026-11-06.0068e8e4`, generated 2026-11-07) was compiled from:

- The Helldivers Wiki: https://helldivers.wiki.gg
- A community Helldivers API: https://helldivers-api.dionatha.com.br (weapons, stratagems, armors, and boosters endpoints)

The catalog's own notes say that item roles, faction fit, and spawner-destruction flags are heuristics and have not been tested in the game.

## AI tools used

Course requirement: the tools we used while building, and how.

| Tool | How we used it |
|---|---|
| Claude | Claude helped the team adapt the application framework to the game, draft code, debug issues, and document setup |
| Google Gemini API | handles the live recommendations and explanations |
| ChatGPT & Codex | review the implementation, prepare an offline demonstration, and assist with evaluation and report drafting |

## Limitations

- The free Gemini tier has rate limits, and the backend limits each client to 10 requests per minute.
