# Export each territory's own scene (terrainSceneSvg) at 3x as PNG, for tools/art/achievement_art.py.
# Usage: python3 tools/art/terrain_export.py <repo> <out_dir>   (needs Python Playwright + Chromium)
import sys, subprocess, time, base64
from playwright.sync_api import sync_playwright
repo,out=sys.argv[1],sys.argv[2]
srv=subprocess.Popen([sys.executable,'-m','http.server','8767','--bind','127.0.0.1'],cwd=repo,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL); time.sleep(1)
try:
  with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--no-sandbox']); pg=b.new_page(viewport={'width':400,'height':400})
    pg.add_init_script("window.__PK_TEST__=true;"); pg.goto('http://127.0.0.1:8767/index.html'); pg.wait_for_timeout(1200)
    for t in range(1,31):
      data=pg.evaluate("""async t=>{const svg=window.__PK_TEST_TOOLS__.terrainSceneSvg(t);const img=new Image();img.src='data:image/svg+xml;charset=utf-8,'+encodeURIComponent(svg);await img.decode();
        const c=document.createElement('canvas');c.width=2880;c.height=1038;const x=c.getContext('2d');x.imageSmoothingEnabled=false;x.drawImage(img,0,0,2880,1038);return c.toDataURL('image/png');}""",t)
      open(f'{out}/t{t}.png','wb').write(base64.b64decode(data.split(',')[1]))
    b.close()
finally: srv.terminate()
print('ok')
