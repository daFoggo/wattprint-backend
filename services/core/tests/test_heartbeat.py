import os

from wattprint_common import heartbeat


def test_each_beat_makes_the_file_young_again(tmp_path, monkeypatch):
    monkeypatch.setattr(heartbeat, "PATH", tmp_path / "heartbeat")
    heartbeat.beat()
    os.utime(heartbeat.PATH, (0, 0))
    heartbeat.beat()
    assert heartbeat.PATH.stat().st_mtime > 0
