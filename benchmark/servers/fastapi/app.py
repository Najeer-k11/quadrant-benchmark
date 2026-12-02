"""FastAPI benchmark target.

Run in production mode: `uvicorn app:app --workers 8 --loop uvloop --http httptools
--no-access-log --log-level warning` (see benchmark/scripts/start_server.sh).
FastAPI's @app.middleware is global-only, so the two route-scoped layers use
dependencies, the idiomatic FastAPI mechanism for per-route behaviour.
"""
import itertools
from typing import Any

from fastapi import Body, Depends, FastAPI, Header, HTTPException, Response
from fastapi.responses import JSONResponse, PlainTextResponse

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
_counter = itertools.count()


@app.exception_handler(HTTPException)
async def http_error(_request, exc: HTTPException):
    return JSONResponse({"error": exc.detail}, status_code=exc.status_code)


@app.get("/plaintext", response_class=PlainTextResponse)
async def plaintext():
    return "Hello, World!"


@app.get("/json")
async def json_handler():
    return {"message": "Hello, World!"}


@app.get("/users/{user_id}")
async def user(user_id: str):
    return {"id": user_id}


@app.get("/search")
async def search(q: str = "", page: int = 1, limit: int = 10):
    return {"q": q, "page": page, "limit": limit}


@app.post("/echo")
async def echo(body: dict[str, Any] = Body(...)):
    return body


async def request_id(response: Response, x_request_id: str | None = Header(default=None)):
    response.headers["x-request-id"] = x_request_id or f"req-{next(_counter)}"


async def auth(authorization: str | None = Header(default=None)) -> str:
    if authorization != "Bearer bench-token":
        raise HTTPException(status_code=401, detail="unauthorized")
    return "bench"


@app.get("/middleware", dependencies=[Depends(request_id)])
async def protected(user: str = Depends(auth)):
    return {"ok": True, "user": user}
