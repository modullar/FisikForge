"""Cognee memory: the only module that talks to Cognee."""
import asyncio
import os
import threading
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
load_dotenv(ROOT / ".env")
# Must be set before cognee is imported.
os.environ.setdefault("SYSTEM_ROOT_DIRECTORY", str(ROOT / ".cognee_system"))
os.environ.setdefault("DATA_ROOT_DIRECTORY", str(ROOT / ".cognee_data"))
os.environ.setdefault("CACHING", "false")
os.environ.setdefault("LOG_LEVEL", "CRITICAL")
os.environ.setdefault("ONTOLOGY_FILE_PATH", str(ROOT / "ontology" / "design_memory.owl"))

LOAD_TIMEOUT_S = 600
RECALL_TIMEOUT_S = float(os.getenv("DM_RECALL_TIMEOUT", "90"))


class AppError(Exception):
    """An error with a message that is safe to show to the user."""


class MemoryNotLoaded(AppError):
    pass


_loop = None


def run(coro, timeout):
    """Run a coroutine on one long-lived loop, so CLI and UI can share it."""
    global _loop
    if _loop is None:
        _loop = asyncio.new_event_loop()
        threading.Thread(target=_loop.run_forever, daemon=True).start()
    future = asyncio.run_coroutine_threadsafe(coro, _loop)
    try:
        return future.result(timeout)
    except TimeoutError:
        future.cancel()
        raise AppError(f"Memory call timed out after {timeout:.0f} s. Try again.")


def require_key():
    if not os.getenv("LLM_API_KEY", "").strip():
        raise AppError("LLM_API_KEY is missing. Add it to .env.")


def _cognee():
    require_key()
    import cognee

    return cognee


def datasets():
    cognee = _cognee()
    from cognee.infrastructure.databases.exceptions import DatabaseNotCreatedError

    try:
        found = run(cognee.datasets.list_datasets(), RECALL_TIMEOUT_S)
    except DatabaseNotCreatedError:
        return []
    return sorted(d.name for d in found)


def forget(dataset):
    cognee = _cognee()
    if dataset in datasets():
        run(cognee.forget(dataset=dataset), LOAD_TIMEOUT_S)
        return True
    return False


def remember(text, dataset):
    cognee = _cognee()
    run(cognee.remember(text, dataset_name=dataset, self_improvement=False), LOAD_TIMEOUT_S)


def recall(query, names=None, top_k=5, context_only=False):
    """Return [{'dataset', 'text'}] for the datasets in names that exist.

    context_only returns the recalled graph context instead of a written answer.
    """
    cognee = _cognee()
    present = datasets()
    wanted = present if names is None else [n for n in names if n in present]
    if not wanted:
        raise MemoryNotLoaded("Memory is not loaded yet. Run: python app.py load")
    from cognee import SearchType

    entries = run(
        cognee.recall(
            query,
            query_type=SearchType.GRAPH_COMPLETION,
            datasets=wanted,
            top_k=top_k,
            only_context=context_only,
        ),
        RECALL_TIMEOUT_S,
    )
    results = []
    for entry in entries:
        text = getattr(entry, "text", None) or getattr(entry, "content", None) or str(entry)
        name = getattr(entry, "dataset_name", None) or (wanted[0] if len(wanted) == 1 else "unknown")
        results.append({"dataset": name, "text": str(text)})
    return results


def graph_html(query, dataset):
    """Cognee's own graph export: the neighbourhood of the graph that matches the query."""
    cognee = _cognee()
    if dataset not in datasets():
        raise MemoryNotLoaded(f"Dataset '{dataset}' is not loaded.")
    path = ROOT / "out" / "graph.html"
    path.parent.mkdir(exist_ok=True)
    return run(
        cognee.visualize_graph(
            str(path), dataset=dataset, query=query, max_nodes=80, include_session_events=False
        ),
        RECALL_TIMEOUT_S,
    )
