"""
Lightweight Static Frontend & Reverse Proxy Server for CampusIQ Portable Mode.

Used automatically by run_app.bat when Node.js is not installed on a target machine.
Serves pre-built frontend/dist/ SPA on port 5173 and proxies /api/* to http://127.0.0.1:8000.
"""
from __future__ import annotations

from pathlib import Path

import httpx
import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import FileResponse

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_DIR = ROOT_DIR / "frontend" / "dist"
BACKEND_BASE = "http://127.0.0.1:8000"

app = FastAPI(title="CampusIQ Portable Frontend Server")


@app.api_route("/api/{path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy_api(path: str, request: Request):
    target_url = f"{BACKEND_BASE}/api/{path}"
    if request.url.query:
        target_url = f"{target_url}?{request.url.query}"

    headers = {k: v for k, v in request.headers.items() if k.lower() not in ("host", "content-length")}
    body = await request.body()

    async with httpx.AsyncClient(timeout=60.0) as client:
        upstream = await client.request(
            method=request.method,
            url=target_url,
            headers=headers,
            content=body,
        )

    excluded = {"content-encoding", "transfer-encoding", "connection"}
    resp_headers = {k: v for k, v in upstream.headers.items() if k.lower() not in excluded}
    return Response(content=upstream.content, status_code=upstream.status_code, headers=resp_headers)


@app.get("/{full_path:path}")
async def serve_spa(full_path: str):
    if not DIST_DIR.exists():
        return Response("frontend/dist not found. Run 'npm run build' in frontend/.", status_code=500)
    candidate = (DIST_DIR / full_path).resolve()
    if full_path and DIST_DIR.resolve() in candidate.parents and candidate.is_file():
        return FileResponse(candidate)
    return FileResponse(DIST_DIR / "index.html")


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=5173, log_level="info")
