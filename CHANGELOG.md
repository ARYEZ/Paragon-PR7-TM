# Changelog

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
