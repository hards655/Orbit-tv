import secrets, time
from urllib.parse import urlencode
from flask import request, jsonify, Response

def install_native(app,call,token):
    def url(path,**params):
        return request.host_url.rstrip("/")+"/msx/"+path+("?" + urlencode(params) if params else "")
    def button(label,action,**kw):
        return dict(title=label,action=action,**kw)
    def page(title,items):
        return jsonify(type="list",headline=title,template={"type":"button","layout":"0,0,4,2","color":"msx-glass"},items=items)
    def input_action(path,k=None,title="Google / URL"):
        u=url(path,**({"k":k} if k else {}))
        return "content:request:interaction:"+u+("&" if "?" in u else "?")+"input={INPUT}|default|ru|"+title+"@http://msx.benzac.de/interaction/input.html"
    def authorized():
        return secrets.compare_digest(request.args.get("k",""),token)
    def native_menu():
        return page("ORBIT TV | Orsay",[
            button("Подключить Chromium",input_action("login",title="Код тестового сервера"),icon="lock"),
            button("HTML клиент (резерв)","link:"+request.host_url,icon="web"),
            button("Диагностика","content:"+url("diagnostic"),icon="info")])
    def dashboard(k):
        return page("ORBIT | Браузер",[
            button("Google / адрес",input_action("open",k),icon="search"),
            button("Страница","content:"+url("view",k=k),icon="web"),
            button("Ссылки страницы","content:"+url("links",k=k),icon="list"),
            button("Назад","content:"+url("command",k=k,cmd="back")),
            button("Обновить","content:"+url("command",k=k,cmd="reload")),
            button("Видео","content:"+url("media",k=k),icon="movie")])
    @app.get("/msx/diagnostic")
    def diagnostic():
        return page("ORBIT | Диагностика",[button("JSON интерфейс доступен","info:MSX JSON OK"),button("JPEG тест","image:"+url("sample"))])
    @app.get("/msx/sample")
    def sample():
        # No remote browser content exposed before login.
        return Response('<svg xmlns="http://www.w3.org/2000/svg" width="640" height="360"><rect width="640" height="360" fill="#123"/><text x="50" y="180" fill="white" font-size="40">Orbit TV</text></svg>',mimetype="image/svg+xml")
    @app.get("/msx/login")
    def login():
        k=request.args.get("input","")
        if not secrets.compare_digest(k,token): return jsonify(action="error:Неверный код")
        return jsonify(action="content:"+url("dashboard",k=k))
    @app.get("/msx/dashboard")
    def dash():
        if not authorized(): return native_menu()
        return dashboard(token)
    @app.get("/msx/open")
    def open_page():
        if not authorized(): return jsonify(action="error:Нет доступа")
        value=request.args.get("input","").strip()
        if not value: return jsonify(action="error:Введите запрос")
        ok,res=call("open",{"url":value})
        return jsonify(action="content:"+url("view",k=token) if ok else "error:"+str(res)[:150])
    @app.get("/msx/view")
    def view():
        if not authorized(): return native_menu()
        k=token
        items=[button("Смотреть страницу","image:"+url("frame",k=k,t=time.time()),icon="image"),
               button("Вверх","content:"+url("command",k=k,cmd="up")),
               button("Вниз","content:"+url("command",k=k,cmd="down")),
               button("Влево","content:"+url("command",k=k,cmd="left")),
               button("Вправо","content:"+url("command",k=k,cmd="right")),
               button("Ссылки","content:"+url("links",k=k)),
               button("Google / URL",input_action("open",k)),
               button("Меню","content:"+url("dashboard",k=k))]
        return jsonify(type="list",headline="ORBIT | Страница",background=url("frame",k=k,t=time.time()),template={"type":"button","layout":"0,0,4,1","color":"msx-glass"},items=items)
    @app.get("/msx/frame")
    def frame():
        if not authorized(): return Response(status=401)
        ok,val=call("frame",{})
        return Response(val,mimetype="image/jpeg") if ok else Response(status=502)
    @app.get("/msx/command")
    def command():
        if not authorized(): return native_menu()
        cmd=request.args.get("cmd")
        scroll={"up":(0,-420),"down":(0,420),"left":(-420,0),"right":(420,0)}
        if cmd in scroll:
            x,y=scroll[cmd]; call("scroll",{"x":x,"y":y})
        elif cmd in ("back","reload"): call(cmd,{})
        return view()
    @app.get("/msx/links")
    def links():
        if not authorized(): return native_menu()
        ok,rows=call("links",{})
        items=[button("Назад к странице","content:"+url("view",k=token))]
        if ok:
            for row in rows: items.append(button(row["title"],"content:"+url("follow",k=token,target=row["url"])))
        return page("ORBIT | Ссылки",items)
    @app.get("/msx/follow")
    def follow():
        if not authorized(): return native_menu()
        call("open",{"url":request.args.get("target","")})
        return view()
    @app.get("/msx/media")
    def media():
        if not authorized(): return native_menu()
        ok,rows=call("media",{})
        items=[button("Назад","content:"+url("view",k=token))]
        if ok:
            for src in rows:
                if src.startswith(("http://","https://")): items.append(button("Открыть видео","video:"+src))
        if len(items)==1: items.append(button("Прямое видео не найдено","info:Нет совместимого потока"))
        return page("ORBIT | Видео",items)
    return native_menu
