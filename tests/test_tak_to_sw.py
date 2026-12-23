"""The bridge between stand-ins of TAK Server and SitaWare HQ, started as an operator starts it: a settings file and one command."""

import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "transformer" / "tests"))
sys.path.insert(0, str(ROOT))

import tak_to_sw  # noqa: E402
from test_direct_c2 import (  # noqa: E402  (the stand-ins of the transformer's own tests)
    FakeExport, FakeIp1, FakeTak, cot_event, free_port, get_feed, nvg_document, tak_delete, tak_drawing, tak_user, wait_for,
)

BASE = {"TAK_HOST": "192.0.2.10", "TAK_CA": "ca.pem", "TAK_CERT": "cert.pem", "TAK_KEY": "key.pem", "SITAWARE_HQ_NVG_USER": "sitaware",
        "SITAWARE_HQ_NVG_PASS": "secret"}


@pytest.mark.parametrize("more,arguments", [
    ({}, ["--from", "tak", "--to", "sitaware"]),
    ({"SITAWARE_FORCE_CONNECT": "192.0.2.20:7000"}, ["--from", "tak", "--to", "sitaware,nffi"]),
    ({"SITAWARE_FORCE_CONNECT": "192.0.2.20:7000", "SITAWARE_FORCE_MESSAGE": "ffi"}, ["--from", "tak", "--to", "sitaware,ffi"]),
    ({"SITAWARE_NVG_EXPORT_URL_FILE": "url"}, ["--from", "tak,sitaware", "--to", "sitaware,tak"]),
])
def test_the_settings_decide_what_is_joined(more, arguments):
    assert tak_to_sw.arguments({**BASE, **more}) == arguments


def test_a_missing_setting_is_named_and_a_wrong_line_too(tmp_path):
    with pytest.raises(SystemExit, match="TAK_HOST"):
        tak_to_sw.arguments({})
    with pytest.raises(SystemExit, match="SITAWARE_FORCE_MESSAGE"):
        tak_to_sw.arguments({**BASE, "SITAWARE_FORCE_CONNECT": "192.0.2.20:7000", "SITAWARE_FORCE_MESSAGE": "nvg"})
    path = tmp_path / "settings.env"
    path.write_text("TAK_HOST=a\nnonsense\n")
    with pytest.raises(SystemExit, match="line 2"):
        tak_to_sw.read_settings(path)
    with pytest.raises(SystemExit, match="settings.env.example"):
        tak_to_sw.read_settings(tmp_path / "none.env")


def test_a_settings_file_is_read_as_written(tmp_path):
    path = tmp_path / "settings.env"
    path.write_bytes(b"\xef\xbb\xbf# note\r\n\r\nTAK_HOST = tak.example.org\r\nSITAWARE_HQ_NVG_PASS=\"a=b #c\"\r\nEMPTY=\r\n")       # as Notepad saves it
    assert tak_to_sw.read_settings(path) == {"TAK_HOST": "tak.example.org", "SITAWARE_HQ_NVG_PASS": "a=b #c"}


def test_every_setting_of_the_example_is_one_the_program_reads():
    example = set(re.findall(r"^#?([A-Z][A-Z0-9_]+)=", (ROOT / "settings.env.example").read_text(encoding="utf-8"), re.M))
    code = "".join(path.read_text(encoding="utf-8") for path in [ROOT / "tak_to_sw.py", ROOT / "transformer" / "direct.py",
                                                                *(ROOT / "transformer" / "layers").rglob("*.py")])
    assert example and {name for name in example if name not in code and name.removeprefix("SITAWARE_HQ") not in code} == set()


class Bridge:
    def __init__(self, settings: Path):
        env = {key: value for key, value in os.environ.items() if not key.startswith(("TAK_", "SITAWARE_", "POD_"))}
        self.process = subprocess.Popen([sys.executable, str(ROOT / "tak_to_sw.py"), "--settings", str(settings)], cwd=settings.parent,
                                        env={**env, "PYTHONUNBUFFERED": "1"}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        self.output = ""
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        for line in self.process.stdout:
            self.output += line

    def stop(self):
        self.process.terminate()
        self.process.wait(15)


def test_the_two_systems_show_each_others_picture(tmp_path):
    tak, sitaware_forces, export, feed_port = FakeTak(), FakeIp1(), FakeExport(), free_port()
    export.body = nvg_document(("unit-1", "BRAVO"), ("urn:efdi:ECHO-1", "ECHO"))
    (tmp_path / "url").write_text(export.url)
    (tmp_path / "url").chmod(0o600)
    settings = tmp_path / "settings.env"
    settings.write_text("\n".join([
        "TAK_HOST=127.0.0.1", "TAK_PORT={}".format(tak.port), "TAK_TLS=0", "TAK_COT_RECONNECT_S=1",
        "SITAWARE_HQ_NVG_PORT={}".format(feed_port), "SITAWARE_HQ_NVG_USER=sitaware", "SITAWARE_HQ_NVG_PASS=secret",
        "SITAWARE_FORCE_CONNECT=127.0.0.1:{}".format(sitaware_forces.port),
        "SITAWARE_NVG_EXPORT_URL_FILE=url", "SITAWARE_NVG_ALLOW_INSECURE_HTTP=1", "SITAWARE_NVG_POLL_S=2", ""]))      # url: beside the settings file

    def feed() -> bytes:
        return get_feed(feed_port, ("sitaware", "secret"))[1]

    bridge = Bridge(settings)
    try:
        wait_for(lambda: len(tak.clients) >= 2 and get_feed(feed_port)[0] == 401, timeout=40, what=lambda: "the start\n" + bridge.output)
        tak.send_all(tak_user("ANDROID-1", "ALPHA") + cot_event("MARK-1", "a-h-G-U-C", 54.3, 25.4, "TANK") + tak_drawing("DRAW-1"))
        wait_for(lambda: b"ANDROID-1" in sitaware_forces.data, what=lambda: "the TAK user in SitaWare\n" + bridge.output)
        wait_for(lambda: b"TANK" in feed() and b"AREA" in feed(), what=lambda: "the TAK marker and drawing in SitaWare\n" + bridge.output)
        wait_for(lambda: b"BRAVO" in tak.sent_by_clients(), what=lambda: "the SitaWare object in TAK\n" + bridge.output)
        time.sleep(3)
        sent = tak.sent_by_clients()
        assert b"ALPHA" not in feed() and b"BRAVO" not in feed()                              # a user is a force track; nothing goes back
        assert b"ALPHA" not in sent and b"TANK" not in sent and b"ECHO" not in sent
        tak.send_all(tak_delete("MARK-1"))
        export.body = nvg_document()
        wait_for(lambda: b"TANK" not in feed(), what=lambda: "the deletion in SitaWare\n" + bridge.output)
        wait_for(lambda: b"t-x-d-d" in tak.sent_by_clients(), what=lambda: "the deletion in TAK\n" + bridge.output)
        kept = list((tmp_path / "state").glob("tak-placed-*.json"))                          # the drawing survives a restart
        wait_for(lambda: list(json.loads(kept[0].read_text())) == ["DRAW-1"], what="the kept drawing")
    finally:
        bridge.stop()
        for fake in (tak, sitaware_forces, export):
            fake.close()
    assert "Traceback" not in bridge.output and export.token not in bridge.output and "secret" not in bridge.output
