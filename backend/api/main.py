"""Ponto de entrada FastAPI do ClipForge AI."""
from __future__ import annotations

from contextlib import asynccontextmanager
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.api.routes_ai_series import router as ai_series_router
from backend.api.routes_automations import router as automations_router
from backend.api.routes_clips import router as clips_router
from backend.api.routes_downloader import router as downloader_router
from backend.api.routes_image_posts import router as image_posts_router
from backend.api.routes_pipeline import router as pipeline_router
from backend.api.routes_publish import router as publish_router
from backend.api.routes_radar import router as radar_router
from backend.api.routes_settings import router as settings_router
from backend.core.automations import automation_runner
from backend.core.config import BASE_DIR, CACHE_DIR, ensure_dirs
from backend.core.publisher import scheduler_worker

ensure_dirs()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    scheduler_worker.start()
    automation_runner.start_scheduler()
    yield
    automation_runner.stop_scheduler()
    scheduler_worker.stop()


app = FastAPI(
    title="ClipForge AI",
    description="Estúdio local-first de criação, adaptação, séries IA, posts de imagem e agendamento multi-rede.",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pipeline_router)
app.include_router(clips_router)
app.include_router(settings_router)
app.include_router(publish_router)
app.include_router(radar_router)
app.include_router(ai_series_router)
app.include_router(image_posts_router)
app.include_router(downloader_router)
app.include_router(automations_router)


@app.get("/api/health")
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "app": "ClipForge AI",
        "version": "2.0.0",
        "tray_managed": "1" if os.environ.get("CLIPFORGE_TRAY_MANAGED") == "1" else "0",
    }


def _ensure_localhost(request: Request) -> None:
    host = (request.client.host if request.client else "") or ""
    if host not in ("127.0.0.1", "::1", "localhost", "testclient", ""):
        raise HTTPException(status_code=403, detail="Controle do servidor permitido apenas localmente.")


def _schedule_process_exit(restart: bool = False) -> None:
    """Encerra (ou reinicia) o servidor uvicorn local de forma limpa após enviar a resposta HTTP."""
    tray_managed = os.environ.get("CLIPFORGE_TRAY_MANAGED") == "1"
    flag_dir = CACHE_DIR
    flag_dir.mkdir(parents=True, exist_ok=True)
    restart_flag = flag_dir / ".restart_requested"
    shutdown_flag = flag_dir / ".shutdown_requested"

    try:
        scheduler_worker.stop()
    except Exception:
        pass

    if restart:
        restart_flag.write_text("1", encoding="utf-8")
        shutdown_flag.unlink(missing_ok=True)
    else:
        shutdown_flag.write_text("1", encoding="utf-8")
        restart_flag.unlink(missing_ok=True)

    def _worker() -> None:
        time.sleep(0.35)
        if restart and not tray_managed:
            # Sem gerenciador de bandeja: relança uvicorn em processo destacado após breve pausa
            py_exe = sys.executable
            creationflags = 0
            if os.name == "nt":
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000) | getattr(
                    subprocess, "DETACHED_PROCESS", 0x00000008
                )
            helper_code = (
                "import time, subprocess, sys; time.sleep(1.0); "
                f"subprocess.Popen([{py_exe!r}, '-m', 'uvicorn', 'backend.api.main:app', "
                "'--host', '127.0.0.1', '--port', '8000'], "
                f"cwd={str(BASE_DIR)!r}, creationflags={creationflags})"
            )
            try:
                subprocess.Popen(
                    [py_exe, "-c", helper_code],
                    cwd=str(BASE_DIR),
                    creationflags=creationflags,
                    close_fds=True,
                )
            except Exception:
                pass
        os._exit(0)

    threading.Thread(target=_worker, daemon=True).start()


@app.post("/api/system/restart")
def system_restart(request: Request) -> dict[str, str]:
    """Reinicia o servidor local do ClipForge AI."""
    _ensure_localhost(request)
    _schedule_process_exit(restart=True)
    return {"status": "restarting", "message": "Reiniciando o servidor ClipForge AI..."}


@app.post("/api/system/shutdown")
def system_shutdown(request: Request) -> dict[str, str]:
    """Encerra o servidor local do ClipForge AI para não consumir recursos em segundo plano."""
    _ensure_localhost(request)
    _schedule_process_exit(restart=False)
    return {"status": "shutting_down", "message": "ClipForge AI encerrado com segurança."}


# Serve o frontend compilado quando existir (modo produção local)
_dist_dir = BASE_DIR / "frontend" / "dist"
if _dist_dir.exists():
    app.mount("/", StaticFiles(directory=str(_dist_dir), html=True), name="frontend")
