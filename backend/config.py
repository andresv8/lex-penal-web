"""Configuración central de LEX PENAL AR."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = PROJECT_ROOT / "config.json"
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "lex_penal.db"
EXTRACTED_ARCHIVES_DIR = DATA_DIR / "extracted_archives"
ONLINE_SOURCES_DIR = DATA_DIR / "fuentes_online"
EXPORTS_DIR = DATA_DIR / "escritos_exportados"
VECTORS_DIR = DATA_DIR / "vectors"
MODELS_CACHE_DIR = DATA_DIR / "models_cache"
LOGS_DIR = DATA_DIR / "logs"
FRONTEND_DIR = PROJECT_ROOT / "frontend"


def resolve_doc_path(stored_path: str | Path) -> Path:
    """Resuelve tanto rutas absolutas locales como rutas relativas portables (ej. biblioteca/... en un pendrive)."""
    p = Path(stored_path)
    if p.is_absolute():
        return p
    return (PROJECT_ROOT / p).resolve()


def ensure_data_dirs() -> None:
    for d in (DATA_DIR, EXTRACTED_ARCHIVES_DIR, ONLINE_SOURCES_DIR, EXPORTS_DIR, VECTORS_DIR, MODELS_CACHE_DIR, LOGS_DIR):
        d.mkdir(parents=True, exist_ok=True)


def load_config() -> dict[str, Any]:
    ensure_data_dirs()
    if CONFIG_PATH.exists():
        with CONFIG_PATH.open("r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "app_name": "LEX PENAL AR",
        "version": "1.0.0",
        "host": "127.0.0.1",
        "port": 8765,
        "strict_read_only_sources": True,
        "source_folders": [],
        "ingestion": {
            "text_workers": 6,
            "ocr_workers": 3,
            "ocr_enabled": True,
            "ocr_dpi": 210,
            "ocr_min_chars_per_page": 45,
            "extract_archives": True,
            "supported_extensions": [
                ".pdf", ".docx", ".doc", ".rtf", ".txt", ".md", ".html", ".htm", ".pptx", ".epub", ".odt"
            ],
            "archive_extensions": [".zip", ".rar", ".7z"],
            "max_pdf_pages_per_batch_commit": 25,
        },
        "semantic": {
            "enabled": True,
            "model_name": "intfloat/multilingual-e5-small",
            "chunk_chars": 1400,
            "chunk_overlap": 220,
            "batch_size": 32,
        },
    }


def save_config(cfg: dict[str, Any]) -> None:
    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
