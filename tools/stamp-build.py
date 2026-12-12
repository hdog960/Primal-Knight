#!/usr/bin/env python3
"""Stamp a new build id into index.html before every push.

Sets <meta name="pk-build">, game.js?v=, audio.js?v=, style.css?v= and the title-bar "ALPHA x.y.z" to one fresh value,
e.g. 0.15.32-b202612061730. Installed Home Screen copies compare pk-build with
the live site and reload (or offer a reload during a siege) when it changes.

Usage:  python3 tools/stamp-build.py [release]   (release defaults to the current one)
"""
import datetime, pathlib, re, sys

root = pathlib.Path(__file__).resolve().parent.parent
index = root / 'index.html'
html = index.read_text(encoding='utf-8')

current = re.search(r'<meta name="pk-build" content="(\d+\.\d+\.\d+)-b\d+">', html)
if not current:
    sys.exit('index.html has no pk-build meta tag')
release = sys.argv[1] if len(sys.argv) > 1 else current.group(1)
if not re.fullmatch(r'\d+\.\d+\.\d+', release):
    sys.exit('release must look like 0.15.32')
build = release + '-b' + datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d%H%M')

html, n_meta = re.subn(r'(<meta name="pk-build" content=")[^"]+(")', r'\g<1>' + build + r'\g<2>', html)
html, n_js = re.subn(r'(src="game\.js\?v=)[^"]+(")', r'\g<1>' + build + r'\g<2>', html)
html, n_css = re.subn(r'(href="style\.css\?v=)[^"]+(")', r'\g<1>' + build + r'\g<2>', html)
html, n_audio = re.subn(r'(src="audio\.js\?v=)[^"]+(")', r'\g<1>' + build + r'\g<2>', html)
html, n_mark = re.subn(r'(✦ ONSLAUGHT <em>ALPHA )[^<]+(</em>)', r'\g<1>' + release + r'\g<2>', html)
if (n_meta, n_js, n_css, n_audio, n_mark) != (1, 1, 1, 1, 1):
    sys.exit(f'expected one of each tag, found meta={n_meta} js={n_js} css={n_css} audio={n_audio} wordmark={n_mark}')
index.write_text(html, encoding='utf-8')
print(build)
