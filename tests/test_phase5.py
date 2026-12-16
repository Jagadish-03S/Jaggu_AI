"""Phase 5 tests: SQLite MemoryStore persistence."""

from pathlib import Path
from memory.sqlite_store import MemoryStore


def test_memory_store_conversations_and_tasks(tmp_path: Path):
    store = MemoryStore(db_path=tmp_path / "test_mem.db")
    store.save_message("user", "Hello JAGGU")
    store.save_message("assistant", "Hello! How can I help?")
    store.log_task("Hello JAGGU")

    msgs = store.get_recent_messages(limit=10)
    assert len(msgs) == 2
    assert msgs[0][0] == "user"
    assert msgs[1][1] == "Hello! How can I help?"

    tasks = store.get_recent_tasks(limit=10)
    assert len(tasks) == 1
    assert tasks[0][0] == "Hello JAGGU"


def test_memory_store_preferences(tmp_path: Path):
    store = MemoryStore(db_path=tmp_path / "test_prefs.db")
    store.set_preference("theme", "dark_navy")
    assert store.get_preference("theme") == "dark_navy"
    assert store.get_preference("missing", "default_val") == "default_val"
