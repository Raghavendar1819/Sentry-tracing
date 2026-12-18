from app.tracing.spans import traced_span


class DummySpan:
    def __init__(self):
        self.data = {}

    def set_data(self, key, value):
        self.data[key] = value


def test_traced_span_sets_metadata(monkeypatch):
    import sentry_sdk

    dummy = DummySpan()

    class SpanContext:
        def __enter__(self):
            return dummy

        def __exit__(self, exc_type, exc, tb):
            return False

    def fake_start_span(**kwargs):
        assert kwargs["op"] == "gen_ai.execute_tool"
        assert kwargs["name"] == "test_tool"
        return SpanContext()

    monkeypatch.setattr(sentry_sdk, "start_span", fake_start_span)
    with traced_span("gen_ai.execute_tool", "test_tool", {"gen_ai.tool.name": "test_tool"}):
        pass

    assert dummy.data["gen_ai.tool.name"] == "test_tool"
