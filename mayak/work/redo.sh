#!/bin/bash
cd "$(dirname "$0")"
while pgrep -f "^python3 render.py$" >/dev/null; do sleep 3; done
for i in 009 010 024 025 028 029 030 031; do rm -f scenes/c$i.mp4; done
CRF=17 python3 render.py > render2.log 2>&1
grep -v Fontc render.log | tail -1; grep -v Fontc render2.log | tail -1; ls scenes/c???.mp4 | wc -l
