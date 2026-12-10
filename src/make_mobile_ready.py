import os, shutil, json, zipfile

src = os.path.expanduser('~/Desktop/Games_Preview')
dst = os.path.expanduser('~/Desktop/Games_Mobile_Ready')
if os.path.exists(dst):
    shutil.rmtree(dst)
shutil.copytree(src, dst)

manifest = {
  "name": "ألعاب Turki Star",
  "short_name": "Turki Star",
  "start_url": "games_ui.html",
  "display": "standalone",
  "background_color": "#19070c",
  "theme_color": "#e5b54b",
  "icons": [
    {
      "src": "assets/games/uefa.webp",
      "sizes": "192x192",
      "type": "image/webp"
    }
  ]
}

with open(os.path.join(dst, 'manifest.json'), 'w', encoding='utf-8') as f:
    json.dump(manifest, f, ensure_ascii=False, indent=2)

sw_content = """
self.addEventListener('install', e => {
  e.waitUntil(
    caches.open('turki-star-games-v1').then(cache => {
      return cache.addAll([
        'games_ui.html',
        'assets/games/uefa.webp',
        'assets/games/greedy-star.webp',
        'assets/games/greedycat.webp',
        'assets/games/jackpot.webp',
        'assets/games/fishing.webp',
        'assets/games/eliminate.webp',
        'assets/games/roulette.webp',
        'assets/games/crash.webp',
        'assets/games/planet-hunt.webp'
      ]);
    })
  );
});

self.addEventListener('fetch', e => {
  e.respondWith(
    caches.match(e.request).then(response => {
      return response || fetch(e.request);
    })
  );
});
"""

with open(os.path.join(dst, 'sw.js'), 'w', encoding='utf-8') as f:
    f.write(sw_content)

with open(os.path.join(dst, 'games_ui.html'), 'r', encoding='utf-8') as f:
    html = f.read()

pwa_script = """
<link rel="manifest" href="manifest.json">
<script>
  if ('serviceWorker' in navigator) {
    navigator.serviceWorker.register('sw.js');
  }
</script>
</head>
"""
html = html.replace('</head>', pwa_script)
with open(os.path.join(dst, 'games_ui.html'), 'w', encoding='utf-8') as f:
    f.write(html)

zip_path = os.path.expanduser('~/Desktop/Games_Mobile_Ready.zip')
if os.path.exists(zip_path):
    os.remove(zip_path)

with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
    for root, dirs, files in os.walk(dst):
        for file in files:
            fp = os.path.join(root, file)
            arcname = os.path.relpath(fp, dst)
            zipf.write(fp, arcname)

print('SUCCESS')
