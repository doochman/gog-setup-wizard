import os
import time

from gog_companion.wine import flatten_compatdata, missing_verbs, run_logged


def test_timeout_kills_the_whole_process_tree(tmp_path):
    pidfile = tmp_path / "grandchild.pid"
    # The shell starts a long-lived grandchild (like wine's helper tree) then waits.
    script = f"sleep 60 & echo $! > {pidfile}; wait"
    start = time.monotonic()
    code, _ = run_logged(["sh", "-c", script], tmp_path / "log", timeout=1, header="t")
    assert code == 124
    assert time.monotonic() - start < 10
    grandchild = int(pidfile.read_text())
    time.sleep(0.2)
    try:
        os.kill(grandchild, 0)
        alive = True
    except ProcessLookupError:
        alive = False
    assert not alive, "grandchild survived the timeout"
    assert "timed out" in (tmp_path / "log").read_text()


def test_run_logged_missing_command(tmp_path):
    assert run_logged(["definitely-not-a-command-xyz"], tmp_path / "log", timeout=5)[0] == 127


def test_run_logged_capture(tmp_path):
    code, out = run_logged(["sh", "-c", "echo hi"], tmp_path / "log", timeout=5, capture=True)
    assert (code, out.strip()) == (0, "hi")


def test_flatten_compatdata(tmp_path):
    (tmp_path / "pfx/drive_c/windows").mkdir(parents=True)
    (tmp_path / "pfx/system.reg").write_text("reg")
    (tmp_path / "version").write_text("1")
    flatten_compatdata(tmp_path)
    assert (tmp_path / "system.reg").read_text() == "reg"
    assert (tmp_path / "drive_c/windows").is_dir()
    assert os.readlink(tmp_path / "pfx") == "."
    flatten_compatdata(tmp_path)  # idempotent on an already-flat prefix
    assert os.readlink(tmp_path / "pfx") == "."


def test_missing_verbs():
    assert missing_verbs({"corefonts", "vcrun2015", "d3dx9"}) == ["xact", "xact_x64"]
    assert missing_verbs(set()) == ["corefonts", "vcrun2019", "d3dx9", "xact", "xact_x64"]
