"""Shared fakes: a recorder that stands in for the octen SDK client."""
import pytest

import tools._common as common


class FakeResponse:
    def __init__(self, data):
        self._data = data

    def to_dict(self):
        return self._data


class Recorder:
    def __init__(self):
        self.calls = []
        self.inits = []
        self.result = FakeResponse({})
        self.error = None

    @property
    def last(self):
        return self.calls[-1] if self.calls else None


class _Resource:
    def __init__(self, rec, name):
        self._rec, self._name = rec, name

    def __getattr__(self, method):
        def call(**kwargs):
            self._rec.calls.append((f"{self._name}.{method}", kwargs))
            if self._rec.error is not None:
                raise self._rec.error
            return self._rec.result

        return call


@pytest.fixture
def fake_octen(monkeypatch):
    rec = Recorder()

    class FakeOcten:
        def __init__(self, **kwargs):
            rec.inits.append(kwargs)

        def __getattr__(self, name):
            return _Resource(rec, name)

    monkeypatch.setattr(common, "Octen", FakeOcten)
    return rec


def invoke(tool_cls, **params):
    """Run a tool's _invoke with a test key and return its messages."""
    return list(tool_cls.from_credentials({"octen_api_key": "test-key"})._invoke(params))
