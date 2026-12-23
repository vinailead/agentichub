"""Exercise the two-pass handoff using two independent SQLite connections."""

import pytest

from agents import spec_discovery as discovery


def test_worker_handoff_without_storing_request_key(tmp_path, monkeypatch):
    path = str(tmp_path / "discovery.sqlite")
    first = discovery._build_discovery_graph(path)
    second = discovery._build_discovery_graph(path)
    try:
        monkeypatch.setattr(discovery, "DISCOVERY_GRAPH", first)
        started = discovery.start_spec_discovery(
            discovery.DiscoveryStartRequest(
                workflow_requirement="Help us route inbound support tickets to humans",
                api_key="fixture-only",
            )
        )
        monkeypatch.setattr(discovery, "DISCOVERY_GRAPH", second)
        config = {"configurable": {"thread_id": started.thread_id}}
        assert "api_key" not in second.get_state(config).values
        assert discovery._request_key.get() is None
        result = discovery.resume_spec_discovery(
            discovery.DiscoveryResumeRequest(thread_id=started.thread_id)
        )
        assert result.status == "completed"
        assert result.pack is not None
        assert "fixture-only" not in repr(list(second.get_state_history(config)))
    finally:
        first.checkpointer.conn.close()
        second.checkpointer.conn.close()


def test_expired_discovery_is_removed(tmp_path, monkeypatch):
    graph = discovery._build_discovery_graph(str(tmp_path / "expiry.sqlite"))
    try:
        monkeypatch.setattr(discovery, "DISCOVERY_GRAPH", graph)
        started = discovery.start_spec_discovery(
            discovery.DiscoveryStartRequest(workflow_requirement="Route inbound support cases.")
        )
        now = discovery.time.time()
        monkeypatch.setattr(discovery.time, "time", lambda: now + 86401)
        with pytest.raises(KeyError, match="expired"):
            discovery.resume_spec_discovery(
                discovery.DiscoveryResumeRequest(thread_id=started.thread_id)
            )
        assert not graph.get_state({"configurable": {"thread_id": started.thread_id}}).values
    finally:
        graph.checkpointer.conn.close()
