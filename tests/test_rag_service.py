from pathlib import Path

import pytest

from app.db.sqlite_store import SQLiteStore
from app.ingestion.service import ingest_file
from app.llm.base import GenerationResult
from app.llm.mock import MockLLMProvider
from app.rag.service import RAGService
from app.retrieval.fts import FTS5Retriever


class RecordingProvider:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    def generate(self, prompt: str) -> GenerationResult:
        self.prompts.append(prompt)
        return GenerationResult(text="The handbook describes the memory engine. [S1]", input_tokens=20, output_tokens=9)


def _service(tmp_path: Path, provider: object, *, max_context_chars: int = 12_000) -> RAGService:
    source = tmp_path / "architecture.md"
    source.write_text(
        "# Memory Engine\n\n"
        "The unified memory engine stores stable project context and retrieves "
        "dynamic information at query time. It uses SQLite FTS5 for lexical retrieval.\n",
        encoding="utf-8",
    )
    store = SQLiteStore(tmp_path / "engine.db")
    ingest_file(source, store, chunk_size=500, chunk_overlap=50)
    return RAGService(
        FTS5Retriever(store),
        provider,  # type: ignore[arg-type]
        top_k=3,
        max_context_chars=max_context_chars,
    )


def test_rag_service_returns_answer_and_traceable_source(tmp_path: Path) -> None:
    provider = RecordingProvider()
    response = _service(tmp_path, provider).ask("How does the memory engine retrieve information?")

    assert response.answer.endswith("[S1]")
    assert response.strategy == "rag"
    assert len(response.sources) == 1
    assert response.sources[0].citation_id == "S1"
    assert response.sources[0].title == "architecture"
    assert response.sources[0].chunk_id
    assert response.sources[0].document_version == 1
    assert response.retrieval_time_ms >= 0
    assert response.generation_time_ms >= 0
    assert response.total_time_ms >= response.retrieval_time_ms
    assert response.input_tokens == 20
    assert response.output_tokens == 9
    assert "[S1]" in provider.prompts[0]
    assert "DOCUMENT CONTEXT:" in provider.prompts[0]


def test_rag_service_uses_mock_provider_without_external_api(tmp_path: Path) -> None:
    response = _service(tmp_path, MockLLMProvider()).ask("SQLite FTS5 retrieval")

    assert "MOCK RESPONSE" in response.answer
    assert "[S1]" in response.answer
    assert response.sources


def test_rag_service_skips_generation_when_nothing_is_retrieved(tmp_path: Path) -> None:
    provider = RecordingProvider()
    response = _service(tmp_path, provider).ask("volcanic geology")

    assert response.sources == ()
    assert "couldn't find relevant information" in response.answer
    assert provider.prompts == []
    assert response.generation_time_ms == 0.0


def test_rag_service_rejects_empty_question(tmp_path: Path) -> None:
    service = _service(tmp_path, RecordingProvider())

    with pytest.raises(ValueError, match="question"):
        service.ask("   ")


def test_rag_service_respects_context_character_budget(tmp_path: Path) -> None:
    provider = RecordingProvider()
    service = _service(tmp_path, provider, max_context_chars=180)
    response = service.ask("memory engine stable context")

    assert response.sources
    context = provider.prompts[0].split("DOCUMENT CONTEXT:\n", 1)[1].split("\n\nANSWER:", 1)[0]
    assert len(context) <= 180
