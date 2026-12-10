"""The background worker starts when the app starts and stops when it shuts down."""
from unittest import mock

from fastapi.testclient import TestClient

import src.main as main


def test_lifespan_starts_and_stops_worker():
    with mock.patch.object(main.worker, "start_auto") as start, \
         mock.patch.object(main.worker, "stop_auto") as stop:
        with TestClient(main.app):
            assert start.called
            assert not stop.called
        assert stop.called
