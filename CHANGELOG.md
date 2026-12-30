# Changelog

## 0.1.6

- **Double-clicking a .cmd runs it, whatever way Windows was told to open it with PR7-TM.** When "Open with" stored
  its command with no quotes round the file (`PR7-TM.exe %1`), a path with spaces, such as
  `G:\PARAGON WORLD\Start Fab Export.cmd`, reached PR7-TM in pieces, none of them a file, so it opened a plain terminal
  in the default folder. PR7-TM now puts such pieces back together. The installer also registers PR7-TM's "Open
  with" command itself, with the path quoted, for .cmd, .bat and .ps1, which mends a command stored the wrong way.
- CI now double-clicks a .cmd the way Explorer does, with both forms of the command, on the installed PR7-TM.

## 0.1.5

- **A double-clicked .cmd runs in PR7-TM.** With PR7-TM as the app for .cmd / .bat files, it opened a plain shell in
  the default folder: the file it was given was ignored. Now the script runs in a tab in its own folder (as Explorer
  runs it), and the tab stays open so its output can be read (Enter closes it, R runs it again). .ps1 scripts run
  through PowerShell (its execution policy still decides), programs as they are; a folder opens a shell there.
- **Drag and drop:** files and folders dropped on the terminal type their paths, quoted when they have spaces, as in
  cmd; Enter runs it.
- **Paths with spaces start on Windows.** A program or script in a folder with a space ("G:\PARAGON WORLD") was
  handed to Windows with its quotes doubled (\"...\") and failed with "is not recognized as an internal or external
  command".
- **A program's last output is kept.** A script that ended at once could show nothing: Windows passes on the last
  output a moment after the program ends, and PR7-TM had stopped reading. It now reads on for a second.

## 0.1.4

- **The header shows the PR7-TM mark alone**, at the left where the word PARAGON was: PARAGON is off every family app's header (the owner's choice). The window's title, the installer and the app's name are unchanged.

## 0.1.3

- **Check for Updates works when GitHub is asked too often.** GitHub answers its update address only 60 times an hour per internet connection, and every family app and PR7-U count against the same 60 (PR7-U asks for all of them at once), so checks stopped at "GitHub couldn’t be reached (rate limit exceeded)". When GitHub says no, the newest release is now read from GitHub's web pages instead (its page, its files list and the notes from its CHANGELOG.md), which that limit doesn't cover; after a "rate limit" answer the pages are used straight away until GitHub resets. A download whose size the pages don't give is checked against its own length, so a broken one is still never run.

## 0.1.2

- The family list (`family.py`) knows the newest Paragon app: PR7-H (batch renamer and media manager),
  so links between the apps and the PR7-U offer find it.

## 0.1.1

- Starts where it's asked: `-d DIR` (also `--workdir`, `--startingDirectory`), and on Linux the folder it was started
  from, as Konsole does; a window that's already open takes the folder over with the launch.
- `-e PROGRAM ARGS…` runs a program in its own tab (Konsole's and xterm's word, used by Plasma's Run in terminal and
  menu entries that need a terminal); the tab stays open when it ends so its output can be read, R runs it again.
  PR7-OS makes PR7-TM Plasma's terminal with this.

## 0.1.0

- First release: a terminal, the way Windows Terminal and PuTTY work.
- Tabs and split panes with Windows Terminal's keys; this PC's shells (PowerShell, Command Prompt, WSL, Git Bash)
  through ConPTY; an administrator window on request.
- SSH with saved sessions: key file, password or agent, keep-alive, a command after connecting, port forwarding;
  host keys checked before signing in; passwords in Windows' Credential Manager; Quick connect.
- Selection, copy and paste (bracketed), scrollback, Find, font size; R restarts an ended pane.
- Terminal colours in the family's hues; OBSIDIAN and AURORA finishes; Check for Updates.
