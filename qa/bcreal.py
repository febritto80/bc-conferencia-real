"""Site real da Beauty & Care, SÓ LENDO: confere a entrada do app por link (0.1.6.1), o link /acesso/ e o painel.
Não envia formulário, não entra como cliente, não cria nada. O único pedido à API é um código inexistente (resposta 400)."""
import json, os, sys, time, traceback
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

SITE = os.environ.get("SITE", "https://esteticabeautycare.com.br").rstrip("/")
which = sys.argv[1]
OUT = "out"; os.makedirs(OUT, exist_ok=True)
rows = []
ESCUTA = "if(!window.__qa){window.__qa=1;window.__erros=[];window.addEventListener('error',function(e){window.__erros.push(String(e.message))});window.addEventListener('unhandledrejection',function(e){window.__erros.push('promessa: '+(e.reason&&e.reason.message))});}"
LAT = "var d=document.documentElement;return Math.max(d.scrollWidth,document.body.scrollWidth)>window.innerWidth+1;"


def make():
    if which == "safari": return webdriver.Safari()
    if which == "firefox":
        o = webdriver.FirefoxOptions(); o.add_argument("-headless"); return webdriver.Firefox(options=o)
    if which == "ios":
        o = webdriver.SafariOptions(); o.set_capability("platformName", "iOS"); o.set_capability("safari:useSimulator", True); o.set_capability("safari:deviceType", "iPhone")
        return webdriver.Safari(options=o)


def ok(nome, cond, extra=""):
    rows.append({"teste": nome, "ok": bool(cond), "extra": str(extra)[:300]}); print(("OK   " if cond else "FALHA ") + nome, extra)


def foto(d, nome):
    try: d.save_screenshot(f"{OUT}/{which}-{nome}.png")
    except Exception: pass


def vai(d, url, espera=2.5):
    d.get(url); WebDriverWait(d, 30, .5).until(lambda x: x.execute_script("return document.readyState") == "complete"); d.execute_script(ESCUTA); time.sleep(espera)


def texto(d): return d.execute_script("return document.body.innerText||''")


def espera(d, cond, t=20):
    try: WebDriverWait(d, t, .5).until(lambda x: cond(x)); return True
    except Exception: return False


d = make()
try:
    if which != "ios": d.set_window_size(390, 844)
    v = str(int(time.time()))
    # 1. app sem link: tela de entrada nova
    vai(d, f"{SITE}/app/?v={v}")
    achou = espera(d, lambda x: x.execute_script("return !!document.querySelector('input.bcx-cod-ac')"))
    t = texto(d)
    wa = d.execute_script("var a=[].slice.call(document.querySelectorAll('a')).filter(function(a){return /Pedir meu acesso/.test(a.textContent)})[0];return a?a.href:''")
    ok("app-entrada-por-link", achou and "use o link de acesso" in t, t[:160].replace("\n", " "))
    ok("app-pedir-acesso-whatsapp-da-clinica", wa.startswith("https://wa.me/5512974017897"), wa[:80])
    ok("app-sem-botao-de-teste", "Cópia de testes" not in t)
    ok("app-sem-erro-e-sem-rolagem-lateral", not d.execute_script("return window.__erros") and not d.execute_script(LAT), d.execute_script("return window.__erros"))
    foto(d, "app-entrar")
    # 2. link de acesso com código que não existe: volta para a entrada com aviso
    vai(d, f"{SITE}/acesso/ZZZZ-ZZZZ?v={v}", 1)
    aviso = espera(d, lambda x: "não" in texto(x).lower() and x.execute_script("return !!document.querySelector('input.bcx-cod-ac')"), 25)
    t = texto(d)
    ok("link-com-codigo-inexistente-avisa", aviso and "/app/" in d.current_url, d.current_url + " | " + t[:200].replace("\n", " "))
    foto(d, "acesso-invalido")
    # 3. painel pede login
    vai(d, f"{SITE}/painel-app/?v={v}", 1)
    ok("painel-pede-login", "wp-login" in d.current_url or "login" in texto(d).lower() or "acesso" in d.current_url, d.current_url)
    # 3b. página do convite da equipe (0.2.0) com link que não existe: abre e avisa, sem criar nada
    vai(d, f"{SITE}/equipe-convite/?t=xxxxxxxx&v={v}", 1)
    cv = espera(d, lambda x: "expirad" in texto(x).lower() or "não vale" in texto(x).lower(), 20)
    ok("convite-equipe-invalido-avisa", cv and not d.execute_script("return window.__erros"), texto(d)[:200].replace("\n", " "))
    foto(d, "convite-invalido")
    # 4. home e clube
    vai(d, f"{SITE}/?v={v}")
    ok("home-sem-erro", "Beauty" in texto(d) and not d.execute_script("return window.__erros"), d.execute_script("return window.__erros"))
    foto(d, "home")
    vai(d, f"{SITE}/clube/?v={v}")
    ok("clube-abre", d.execute_script("return !!document.getElementById('bcc-form')") and not d.execute_script("return window.__erros"))
    # 5. travas de segurança da 0.2.1 (só lendo)
    vai(d, f"{SITE}/xmlrpc.php", 0.5)
    ok("xmlrpc-bloqueado", "403" in d.title or "Forbidden" in texto(d) or "403" in texto(d), d.title)
    vai(d, f"{SITE}/wp-json/bc/v1?v={v}", 0.5)
    ok("rotas-do-app-ocultas", "rest_no_route" in texto(d) or "404" in texto(d) or "Not Found" in texto(d) or "não" in texto(d).lower(), texto(d)[:120])
    # 6. página de tratamento e consultora virtual (só abre, não envia nada)
    vai(d, f"{SITE}/procedimentos/drenagem-linfatica/?v={v}")
    ok("tratamento-abre", "Drenagem" in texto(d) and not d.execute_script("return window.__erros"), d.execute_script("return window.__erros"))
    foto(d, "tratamento")
    b = d.execute_script("return document.querySelector('[aria-label=\"Abrir a consultora de estética\"]')")
    if b: d.execute_script("arguments[0].click()", b)
    con = espera(d, lambda x: "consultora da" in texto(x).lower(), 20)
    ok("consultora-responde", con and not d.execute_script("return window.__erros"), texto(d)[-160:].replace("\n", " "))
    foto(d, "consultora")
except Exception:
    ok("execucao", False, traceback.format_exc()[-280:])
finally:
    try: d.quit()
    except Exception: pass
json.dump(rows, open(f"{OUT}/{which}.json", "w"), ensure_ascii=False, indent=1)
print(sum(1 for r in rows if not r["ok"]), "falhas")
