import json
import os
import subprocess
import sys

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from conftest import wait
from pr7tm import __version__, sessions
from pr7tm.main_window import SessionsPage, Tab

ECHO = b"echo hi-%NUMBER_OF_PROCESSORS%-there\r" if sys.platform == "win32" else b"echo hi-$((6*7))-there\r"


def shown(v, text):
    return wait(lambda: text in v.term.screen_text(), 20)


def shown_whole(v, text):
    """Text that may wrap across screen lines (long temp paths do on Windows)."""
    return wait(lambda: text in v.term.screen_text().replace("\n", ""), 20)


def test_a_tab_runs_a_real_shell_and_types(window):
    v = window.new_tab()
    assert wait(lambda: v.started and v.term.screen_text().strip())
    QTest.keyClicks(v, "echo typed-in")
    QTest.keyClick(v, Qt.Key.Key_Return)
    assert shown(v, "typed-in\n") or shown(v, "typed-in")
    v.backend.write(ECHO)
    assert wait(lambda: "-there" in v.term.screen_text().split("echo hi-")[-1], 20)
    assert window.tabbar.count() == 1 and window.status.text().endswith(f"{v.term.cols} × {v.term.lines}")
    window.grab()


def test_splits_focus_and_closing(window):
    v = window.new_tab()
    wait(lambda: v.started)
    right = window.split(Qt.Orientation.Horizontal)
    down = window.split(Qt.Orientation.Vertical)
    wait(lambda: down.height() > 0 and right.height() > 0 and down.y() > 0, 5)     # laid out
    t = window.tab()
    assert isinstance(t, Tab) and len(t.panes()) == 3 and t.current is down
    window.move_focus("Up")
    assert t.current is right
    window.move_focus("Left")
    assert t.current is v
    window.close_pane(down)
    assert len(t.panes()) == 2
    window.close_pane(right)
    assert t.panes() == [v] and t.root is v
    window.close_pane(v)
    assert window.tabbar.count() == 0


def test_copy_paste_and_selection(window, qapp):
    v = window.new_tab()
    wait(lambda: v.started and v.term.screen_text().strip())
    v.backend.write(b"echo selectable-text\r")
    assert shown(v, "selectable-text\n") or shown(v, "selectable-text")
    hits = v.term.find("selectable-text")
    r, c = hits[-1]
    v.sel_start, v.sel_end = (r, c), (r, c + len("selectable-text") - 1)
    QTest.keyClick(v, Qt.Key.Key_C, Qt.KeyboardModifier.ControlModifier)     # Ctrl+C with a selection copies
    assert qapp.clipboard().text() == "selectable-text" and v.selected_text() == ""
    qapp.clipboard().setText("echo pasted-in\n")
    QTest.keyClick(v, Qt.Key.Key_V, Qt.KeyboardModifier.ControlModifier)
    assert shown(v, "pasted-in\n") or wait(lambda: v.term.screen_text().count("pasted-in") >= 2)


def test_find(window):
    v = window.new_tab()
    wait(lambda: v.started and v.term.screen_text().strip())
    v.backend.write(b"echo needle-one\r")
    assert shown(v, "needle-one")
    window.show_find()
    window.find_edit.setText("NEEDLE")
    assert len(v.hits) >= 1 and window.find_count.text().endswith(f"of {len(v.hits)}")
    window.grab()
    window.hide_find()
    assert v.hits == []


def test_program_end_enter_closes_r_restarts(window):
    v = window.new_tab()
    wait(lambda: v.started and v.term.screen_text().strip())
    v.backend.write(b"exit\r")
    assert wait(lambda: v.ended)
    assert "Enter closes this pane" in v.term.screen_text()
    QTest.keyClick(v, Qt.Key.Key_R)
    new = window.pane()
    assert new is not v and wait(lambda: new.started)
    new.backend.write(b"exit\r")
    assert wait(lambda: new.ended)
    QTest.keyClick(new, Qt.Key.Key_Return)
    assert window.tabbar.count() == 0


def test_admin_profile_asks_windows(window):
    asked = []
    window.answers["elevate"] = lambda p: asked.append(p.name) or True
    assert window.new_tab(1) is None and asked == [window.profiles[1].name]


def test_new_tab_menu_lists_profiles_and_sessions(window, data):
    window.sessions = [sessions.Session("NAS", "nas.local", user="ari")]
    m = window.new_tab_menu()
    texts = [a.text() for a in m.actions() if a.text()]
    names = [p.name for p in window.profiles]
    assert texts[:3] == ["THIS PC", *names[:2]]
    assert "SAVED SESSIONS" in texts and "NAS  ·  ari@nas.local" in texts and "Quick connect…" in texts


def test_ssh_tab_through_the_window(window, ssh_server):
    asked = []
    window.answers.update({"hostkey": lambda p: asked.append("hostkey") or True,
                           "password": lambda s: asked.append("password") or "s3cret pass"})
    window.answers["text"] = f"ari@127.0.0.1:{ssh_server.port}"
    v = window.quick_connect()
    assert v is not None and shown(v, "Welcome to the test server")
    assert asked == ["hostkey", "password"]
    QTest.keyClicks(v, "echo over ssh")
    QTest.keyClick(v, Qt.Key.Key_Return)
    assert wait(lambda: "over ssh\n" in v.term.screen_text().split("echo over ssh")[-1])
    v.backend.write(b"colours\r")
    assert shown(v, "green blue")
    window.grab()                                               # green and blue drawn in family colours
    window.answers["text"] = "not an address"
    assert window.quick_connect() is None and "isn't an address" in window.said[-1][1]


def test_sessions_page_saves_and_opens(window, data, ssh_server):
    page = window.show_sessions()
    assert isinstance(page, SessionsPage) and window.tabbar.tabText(window.tabbar.currentIndex()) == "Sessions"
    page.new()
    page.f_name.setText("Test box")
    page.f_host.setText("127.0.0.1")
    page.f_port.setValue(ssh_server.port)
    page.f_user.setText("ari")
    page.f_auth.setCurrentIndex(page.f_auth.findData("password"))
    page.f_secret.setText("s3cret pass")
    page.f_then.setText("echo from-the-session")
    page.f_folder.setCurrentText("Home")
    page.f_here.setText("127.0.0.1:18022")
    page.f_there.setText("localhost:22")
    page.add_forward()
    s = page.save()
    assert s and sessions.load()[0].folder == "Home" and sessions.secret(s.id) == "s3cret pass"
    assert "s3cret" not in open(sessions.path()).read()
    assert page.tree.topLevelItem(0).text(0) == "Home"
    s.forwards = []                                             # not opening a port in this test
    sessions.save(window.sessions)
    page.f_here.clear()
    page.fw.clear()
    window.answers["hostkey"] = True
    page.open()
    v = window.pane()
    assert shown(v, "from-the-session")
    page = window.show_sessions()
    page.fill(s.id)
    assert page.hostkey.text().startswith("Known host key")
    window.answers["confirm"] = True
    assert page.delete() and sessions.load() == [] and sessions.secret(s.id) == ""


def test_selftest(tmp_path):
    out = tmp_path / "self.json"
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, "-m", "pr7tm", "--selftest", str(out)], cwd=root, capture_output=True,
                       text=True, timeout=180)
    got = json.loads(out.read_text())
    assert r.returncode == 0, (got, r.stderr)
    assert got["version"] == __version__ and got["echo"] and got["panes"] == 2 and got["resized"] and got["fonts"]


def test_second_start_hands_over():
    code = ("import sys, os; sys.path.insert(0, sys.argv[1]); os.environ['QT_QPA_PLATFORM']='offscreen';"
            "from PySide6.QtWidgets import QApplication; a = QApplication([]);"
            "from pr7tm import app; print(app.hand_over([]))")
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    r = subprocess.run([sys.executable, "-c", code, root], capture_output=True, text=True, timeout=60)
    assert r.stdout.strip() == "False"


def test_family_list_is_whole():
    from pr7tm import family
    assert len(set(family.APPS.values())) == len(family.APPS) and {"PR7-HW", "PR7-BK", "PR7-TM"} <= set(family.APPS)


def test_start_words_konsole_and_windows_terminal(tmp_path):
    """-d / --workdir / --startingDirectory name the folder, -e takes the rest; one word with spaces is a shell line."""
    from pr7tm.app import split_start
    assert split_start(["--workdir", str(tmp_path), "-e", "htop", "-d"]) == (str(tmp_path), ["htop", "-d"], [])
    assert split_start(["-d", str(tmp_path)]) == (str(tmp_path), None, [])
    assert split_start([f"--workdir={tmp_path}", "--profile", "bash"]) == (str(tmp_path), None, ["--profile", "bash"])
    assert split_start(["-d", str(tmp_path / "missing")])[0] is None        # a folder that isn't there: the default
    if sys.platform != "win32":
        assert split_start(["-e", "ls -l | wc -l"])[1] == ["/bin/sh", "-c", "ls -l | wc -l"]


def test_the_shell_starts_in_the_asked_folder(window, tmp_path):
    """What Plasma's Open Terminal Here does: the shell really runs there (asked with pwd)."""
    from pr7tm.app import open_from_args
    folder = tmp_path / "here and there"
    folder.mkdir()
    assert open_from_args(window, ["-d", str(folder)])
    v = window.tab().current
    assert v.spec[0] == "profile" and v.spec[2] == str(folder)
    assert wait(lambda: v.started and v.term.screen_text().strip())
    v.backend.write(b"pwd\r")
    assert shown_whole(v, str(folder))
    split = window.split(Qt.Orientation.Horizontal)                       # a split beside it starts there too
    assert split.backend.cwd == str(folder)


def test_e_runs_the_program_and_r_runs_it_again(window, tmp_path):
    """Run in terminal: the program's output in its own tab, kept on screen after it ends; R runs it again."""
    from pr7tm.app import open_from_args
    if sys.platform == "win32":
        command = ["cmd.exe", "/c", "echo ran-it-%CD% & ping -n 3 127.0.0.1 > nul"]   # ConPTY shows output of a
                                                                                       # program still running
    else:
        command = ["/bin/sh", "-c", "echo ran-it-$(pwd)"]
    assert open_from_args(window, ["-d", str(tmp_path), "-e", *command])
    v = window.tab().current
    assert v.spec == ("command", command, str(tmp_path))
    assert shown_whole(v, f"ran-it-{tmp_path}") and wait(lambda: v.ended, 20)
    assert window.tabbar.count() == 1                                     # still there to be read
    window.restart_pane(v)
    new = window.tab().current
    assert new is not v and wait(lambda: new.ended, 20)
    assert f"ran-it-{tmp_path}" in new.term.screen_text().replace("\n", "")


def test_a_second_start_brings_its_folder(window, tmp_path, data):
    """The hand-over carries the launch folder: a running window opens the new tab where the second start was."""
    from pr7tm.app import listen
    assert listen(window) is not None
    folder = tmp_path / "second"
    folder.mkdir()
    before = window.tabbar.count()
    code = ("import sys; sys.path.insert(0, %r); from pr7tm import app; from PySide6.QtCore import QCoreApplication; "
            "a = QCoreApplication([]); print(app.hand_over([], app.launch_dir()))"
            % str(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    # the window keeps answering while the second start runs (a blocked event loop never accepts it: on Windows the
    # pipe then drops the connection when the second start exits)
    proc = subprocess.Popen([sys.executable, "-c", code], cwd=folder, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, env=dict(os.environ))
    assert wait(lambda: proc.poll() is not None, 30)
    stdout, stderr = proc.communicate()
    assert "True" in stdout, stderr
    assert wait(lambda: window.tabbar.count() == before + 1)
    if sys.platform != "win32":
        assert window.tab().current.backend.cwd == str(folder)
    window.instance_server.close()


def test_a_script_opened_with_pr7tm_runs_in_its_own_folder(window, tmp_path):
    """Windows' "Open with PR7-TM" / a double click on a .cmd: the file runs in a tab, in its own folder (as Explorer
    runs it), not a plain shell in the default folder; the tab stays to be read."""
    from pr7tm.app import file_command, open_from_args
    folder = tmp_path / "Paragon World"                                   # a space, like the owner's folder
    folder.mkdir()
    if sys.platform == "win32":
        script = folder / "Start Fab Export.cmd"
        script.write_text("@echo ran-it-%CD%\r\n")
        expect = ["cmd.exe", "/c", str(script)]
    else:
        script = folder / "start export.sh"
        script.write_text("echo ran-it-$(pwd)\n")
        expect = ["/bin/sh", str(script)]
    assert file_command(str(script), []) == expect
    assert open_from_args(window, [str(script)])
    v = window.tab().current
    assert v.spec == ("command", expect, str(folder))
    assert wait(lambda: f"ran-it-{folder}" in v.term.screen_text().replace("\n", ""), 20), v.term.screen_text()
    assert file_command(str(folder / "notes.txt"), []) is None and file_command("x.BAT", ["a"]) == ["cmd.exe", "/c",
                                                                                                  "x.BAT", "a"]
    assert file_command("tool.ps1", []) == ["powershell.exe", "-NoLogo", "-NoProfile", "-File", "tool.ps1"]
    assert open_from_args(window, [str(folder)])                          # a folder: a shell there
    assert window.tab().current.spec[0] == "profile" and window.tab().current.spec[2] == str(folder)


def test_dropped_files_type_their_paths(window, tmp_path):
    """Files dropped on the terminal type their paths, quoted when they need it (cmd's and Windows Terminal's way):
    Enter then runs it."""
    from PySide6.QtCore import QMimeData, QPoint, QPointF, QUrl
    from PySide6.QtGui import QDragEnterEvent, QDropEvent
    from pr7tm.termview import quote_path
    assert quote_path(r"C:\Tools\run.cmd", True) == r"C:\Tools\run.cmd"
    assert quote_path(r"G:\PARAGON WORLD\Start Fab Export.cmd", True) == r'"G:\PARAGON WORLD\Start Fab Export.cmd"'
    assert quote_path("/home/me/a b", False) == "'/home/me/a b'"
    a, b = tmp_path / "plain.txt", tmp_path / "with space.txt"
    a.write_text("x")
    b.write_text("y")
    window.new_tab()
    v = window.tab().current
    assert wait(lambda: v.started and v.term.screen_text().strip())
    md = QMimeData()
    md.setUrls([QUrl.fromLocalFile(str(a)), QUrl.fromLocalFile(str(b))])
    assert v.acceptDrops()
    # Qt delivers drop events only during a real drag (which offscreen tests can't start): its handlers directly
    enter = QDragEnterEvent(QPoint(20, 20), Qt.DropAction.CopyAction, md, Qt.MouseButton.LeftButton,
                            Qt.KeyboardModifier.NoModifier)
    v.dragEnterEvent(enter)
    assert enter.isAccepted()
    drop = QDropEvent(QPointF(20, 20), Qt.DropAction.CopyAction, md, Qt.MouseButton.LeftButton,
                      Qt.KeyboardModifier.NoModifier)
    v.dropEvent(drop)
    assert drop.isAccepted()
    typed = f"{quote_path(str(a))} {quote_path(str(b))}"
    # a line may wrap right at the space between them, and a screen line keeps no trailing space: compare without
    assert wait(lambda: "".join(typed.split()) in "".join(v.term.screen_text().split()), 20), v.term.screen_text()


def test_a_path_split_at_its_spaces_is_put_back(window, tmp_path):
    """An "Open with" command with %1 unquoted hands the file over in pieces ("...\\Paragon", "World\\Start", "Fab",
    "Export.cmd"): the pieces that make an existing file are joined back and it runs, as a quoted path does."""
    from pr7tm.app import joined_path, open_from_args
    folder = tmp_path / "Paragon World"
    folder.mkdir()
    script = folder / ("Start Fab Export.cmd" if sys.platform == "win32" else "start fab export.sh")
    script.write_text("@echo split-ok\r\n" if sys.platform == "win32" else "echo split-ok\n")
    pieces = str(script).split(" ")
    assert len(pieces) == 4
    assert joined_path(pieces) == [str(script)]
    assert joined_path(pieces + ["arg"]) == [str(script), "arg"]                   # words after it stay arguments
    assert joined_path(["-d", "x"]) == ["-d", "x"] and joined_path(["nothing here"]) == ["nothing here"]
    assert open_from_args(window, pieces)
    v = window.tab().current
    assert v.spec[0] == "command" and v.spec[2] == str(folder)
    assert wait(lambda: "split-ok" in v.term.screen_text(), 20), v.term.screen_text()
