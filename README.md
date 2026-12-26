# Orbit Chromium TV
Experimental remote Chromium client for Samsung Orsay / Media Station X. GitHub Actions runs automated development tests only. For actual browsing, deploy on a personal Linux host or cloud VM.

Run `pip install -r requirements.txt`, `playwright install chromium`, install ffmpeg, then `ORBIT_TOKEN=your-long-random-token python server.py`. Open the server in a browser, enter the token. MSX start parameter is the server host; `/msx/start.json` provides its menu. HTTPS reverse proxy recommended. Do not expose an unauthenticated instance. One browser session per server; no DRM support. Compatibility with H6400 is experimental.
