"""Tiny Flask server + single-file web UI (no CDN, works offline)."""
from __future__ import annotations

from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from .bot import Bot

STATIC = Path(__file__).parent / "static"
MAX_QUESTION_CHARS = 500


def create_app(bot: Bot) -> Flask:
    app = Flask(__name__, static_folder=None)

    @app.get("/")
    def home():
        return send_from_directory(STATIC, "index.html")

    @app.get("/api/health")
    def health():
        return jsonify(
            status="ok",
            chunks=len(bot.retriever.chunks),
            id_records=len(bot.records),
            dense_retrieval=bot.retriever.dense_enabled,
            llm=bot.cfg.ollama_model if bot.llm else None,
        )

    @app.post("/api/ask")
    def ask():
        payload = request.get_json(silent=True) or {}
        question = str(payload.get("question", "")).strip()
        if not question:
            return jsonify(error="question is required"), 400
        if len(question) > MAX_QUESTION_CHARS:
            return jsonify(error=f"question too long (max {MAX_QUESTION_CHARS} chars)"), 400
        return jsonify(bot.ask(question).to_dict())

    return app
