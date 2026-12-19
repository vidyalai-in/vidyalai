# Repo choice, written before any test selection was run (2026-12-19)
Pool: Python repos already cloned for earlier series. Need: at least 150 first-parent steps, at least 80 of the last 150
touching package source, suite passes offline on Python 3.12 in under 30 s serially, pure Python.
Take two with different shapes: many independent modules (no file in more than 1/4 of the source steps), and a shared core
(one file in at least 1/4 of the source steps). First that qualifies in each list:
independent: boltons, icalendar, networkx. shared core: click, mistune, lark.
