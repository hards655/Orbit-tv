import os, threading, queue, secrets, subprocess, io
from urllib.parse import urlsplit, quote_plus
from flask import Flask, request, jsonify, Response, send_from_directory
from playwright.sync_api import sync_playwright
app=Flask(__name__)
token=os.environ.get("ORBIT_TOKEN") or secrets.token_urlsafe(24)
jobs=queue.Queue()
def browser_worker():
    with sync_playwright() as p:
        browser=p.chromium.launch()
        page=browser.new_page(viewport={"width":960,"height":540})
        page.goto("about:blank")
        while True:
            cmd,args,result=jobs.get()
            try:
                if cmd=="open":
                    s=args["url"].strip()
                    if not s.startswith(("https://","http://")):
                        s="https://"+s if "." in s and " " not in s else "https://www.google.com/search?q="+quote_plus(s)
                    page.goto(s,wait_until="domcontentloaded",timeout=25000)
                elif cmd=="click": page.mouse.click(max(0,min(959,int(args["x"]))),max(0,min(539,int(args["y"]))))
                elif cmd=="scroll": page.mouse.wheel(int(args.get("x",0)),int(args.get("y",0)))
                elif cmd=="text": page.keyboard.insert_text(str(args["text"])[:2000])
                elif cmd=="key":
                    if args["key"] in ("Enter","Backspace","Tab","Escape"): page.keyboard.press(args["key"])
                elif cmd=="back": page.go_back(wait_until="domcontentloaded",timeout=15000)
                elif cmd=="reload": page.reload(wait_until="domcontentloaded",timeout=15000)
                elif cmd=="frame": result.put((True,page.screenshot(type="jpeg",quality=65,timeout=10000))); continue
                elif cmd=="media":
                    result.put((True,page.evaluate("Array.from(document.querySelectorAll('video')).map(v=>v.currentSrc||v.src).filter(Boolean)"))); continue
                result.put((True,{"url":page.url}))
            except Exception as e: result.put((False,str(e)))
def call(cmd,args):
    q=queue.Queue(1); jobs.put((cmd,args,q))
    try: return q.get(timeout=40)
    except queue.Empty: return False,"Browser timeout"
@app.before_request
def auth():
    if request.path.startswith("/api/") and not secrets.compare_digest(request.headers.get("X-Orbit-Token",""),token): return jsonify(error="Unauthorized"),401
@app.route("/")
def home(): return send_from_directory(".", "index.html")
@app.route("/msx/start.json")
def msx(): return jsonify(name="Orbit TV",version="1.0.0",parameter="content:"+request.host_url+"msx/menu.json")
@app.route("/msx/menu.json")
def menu(): return jsonify(type="list",headline="Orbit TV",items=[{"title":"Orbit Chromium","action":"link:"+request.host_url}])
@app.post("/api/action")
def action():
    data=request.get_json() or {}; cmd=data.pop("cmd","")
    if cmd not in ("open","click","scroll","text","key","back","reload","media"): return jsonify(error="Unknown command"),400
    ok,val=call(cmd,data)
    return jsonify(result=val) if ok else (jsonify(error=val),502)
@app.get("/api/frame")
def frame():
    ok,val=call("frame",{})
    return Response(val,mimetype="image/jpeg",headers={"Cache-Control":"no-store"}) if ok else (jsonify(error=val),502)
if __name__=="__main__":
    print("Orbit token:",token,flush=True)
    threading.Thread(target=browser_worker,daemon=True).start()
    app.run(host="0.0.0.0",port=int(os.environ.get("PORT","8080")),threaded=True)
