import logging
import os
import time
from collections import defaultdict, deque

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware

import llm
from data import META
from retrieve import candidate_pool, enemy_notes, item_exists
from schemas import Loadout, LoadoutRequest
from validate import to_loadout, validate

load_dotenv()
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("loadout")

app = FastAPI(title="Helldivers 2 Loadout Builder API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")],
    allow_methods=["POST", "GET"],
    allow_headers=["*"],
)

# Simple per-IP limit: the free Gemini tier has low request limits.
LIMIT, WINDOW = 10, 60
hits: dict[str, deque] = defaultdict(deque)


def rate_limit(request: Request):
    ip = request.client.host if request.client else "unknown"
    now = time.time()
    q = hits[ip]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        raise HTTPException(429, "Too many requests. Wait a minute and try again.")
    q.append(now)


@app.get("/api/health")
def health():
    return {"status": "ok", "model": llm.MODEL, "data_version": META.get("dataVersion")}


@app.post("/api/recommend", response_model=Loadout)
def recommend(req: LoadoutRequest, request: Request):
    rate_limit(request)

    if req.include and not item_exists(req.include):
        raise HTTPException(422, f"No item matches '{req.include}'. Check the spelling or leave it blank.")

    pool = candidate_pool(req)
    for slot, items in pool.items():
        if not items:
            raise HTTPException(422, f"No {slot} available for those picks. Try a different armor class.")

    notes = enemy_notes(req)
    problems: list[str] = []
    for attempt in (1, 2):  # one try, plus one retry with the problems listed
        try:
            choice = llm.ask_llm(req, pool, notes, problems)
        except Exception as e:
            log.exception("LLM call failed")
            raise HTTPException(502, "The AI service is unavailable right now. Try again in a minute.") from e
        problems = validate(choice, req, pool)
        log.info("attempt=%d enemy=%s playstyle=%s ok=%s problems=%s",
                 attempt, req.enemy, req.playstyle, not problems, problems)
        if not problems:
            return to_loadout(choice)
    raise HTTPException(502, "Could not build a valid loadout. Try again or change your picks.")
