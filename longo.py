"""Video longo do Bem-vindo ao Mundo Real (16:9, ~8 min), seg/qua/sex 18h, 100% animado em HyperFrames, sem o boneco (desde 16/12/2026).
Os Shorts continuam com o mascote (diario.yml). O motor de cenas e o do Dux Mundi (repo publico marcelouehara/duxmundi-render,
baixado em motor/ pelo longo.yml), com MARCA=bvamr: folha de caderno, traco preto grosso, cores chapadas, Nunito, icones Tabler (MIT).

JOB (env, JSON = client_payload.job): {"id", "title", "youtube_description", "thumb_text", "thumb_paises": [ISO3],
  "hashtags": [], "chapters": [{"title", "first_scene"}], "scenes": [{"narration", "cena": {"tipo", ...}}],
  "thumb_icone"?, "fontes": [titulos], "fontes_url": [urls], "pergunta", "publicar_em"?, "teste"?, "previa"?}
teste: 6 cenas, nao sobe. previa: video inteiro, sobe NAO LISTADO (so com o link) para o Marcelo aprovar.
Voz: a do Marcelo (secret FISH_VOICE) no modelo gratis s2.1-pro-free; nunca cai para o s1 pago.
Saida: out/longo.json, out/thumb.jpg, out/longo.mp4.
Motor novo (31/12/2026, aprovado pelo Marcelo): ritmo/lousa do duxmundi-render (branch ritmo). As falas viram telas de ~4 s
(beats.py, gpt-6.1-sol) no caderno com Rough.js e objetos 3D; sem legenda na tela (o YouTube gera). O campo "cena" do roteiro e ignorado.
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("MARCA", "bvamr")
sys.path.insert(0, os.path.abspath("motor"))
import comum as cm  # noqa: E402
import geo_hf as g  # noqa: E402
import capa_ia  # noqa: E402
import ritmo  # noqa: E402
import beats  # noqa: E402

MAX_CENAS = 56
VOZ = os.environ["FISH_VOICE"]  # voz clonada do Marcelo ("Marcelo Educativo")
AVISO_DESC = "Animações ilustrativas. Narração baseada em fatos documentados."

job = json.loads(os.environ["JOB"])
teste, previa = bool(job.get("teste")), bool(job.get("previa"))
for p in ("work", "out"):
    os.makedirs(p, exist_ok=True)
PROJ = os.path.abspath("work/proj")
shutil.rmtree(PROJ, ignore_errors=True)
os.makedirs(f"{PROJ}/assets/audio", exist_ok=True)
res = {"id": job["id"], "title": job["title"], "teste": teste, "previa": previa}

cenas = job["scenes"][:MAX_CENAS]
capitulos = {max(0, int(c["first_scene"]) - 1): (k + 1, c["title"]) for k, c in enumerate(job.get("chapters") or [])}
capitulos = {k: v for k, v in capitulos.items() if k < len(cenas)}

falas = beats.gerar([c["narration"] for c in cenas])
with ThreadPoolExecutor(3) as ex:
    list(ex.map(lambda ic: cm.fish(ic[1]["narration"], f"{PROJ}/assets/audio/f{ic[0]:02d}.mp3", VOZ), enumerate(cenas)))
duracoes = [round(cm.dur(f"{PROJ}/assets/audio/f{i:02d}.mp3"), 2) for i in range(len(cenas))]
print("voz ok", round(sum(duracoes)), "s", flush=True)

total, tipos, ncortes = ritmo.montar(PROJ, falas, duracoes, fontes=[])
res["tipos"] = {t: tipos.count(t) for t in sorted(set(tipos))}
res["cortes"] = ncortes + 1
mmss = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"
marcas = ["0:00 Introdução"] if 0 not in capitulos else []
for i in sorted(capitulos):
    marcas.append(f"{mmss(0 if not marcas else ritmo.INI_FALA.get(i, 0))} {capitulos[i][1]}")
print("projeto ok", round(total), "s", ncortes + 1, "cortes", res["tipos"], flush=True)
cm.run(*cm.HF, "render", PROJ, "-o", os.path.abspath("work/anim.mp4"), "--crf", "20", "--quiet", quiet=False)
cm.mixar("work/anim.mp4", "out/longo.mp4", total, musica=os.path.abspath("assets/trilha.mp3"), vol=0.08)
res["duracao"] = round(cm.dur("out/longo.mp4"))
res["capitulos"] = marcas

# capa: folha de caderno, texto grande e o icone do tema
CAPA = os.path.abspath("work/capa")
os.makedirs(CAPA, exist_ok=True)
# capa com o boneco desenhado para o tema (kie); se a IA falhar, a capa antiga de caderno
if not capa_ia.gerar("bvamr", job, CAPA):
    open(f"{CAPA}/index.html", "w").write(g.capa_html(job.get("thumb_text") or job["title"], [], icone=job.get("thumb_icone")))
shutil.copy(f"{PROJ}/hyperframes.json", f"{CAPA}/hyperframes.json")
cm.run(*cm.HF, "snapshot", CAPA, "--at", "0.5", "--no-end", "-o", os.path.abspath("work/capa_snap"), quiet=False)
png = next(os.path.join(dp, f) for dp, _, fs in os.walk("work/capa_snap") for f in fs if f.endswith(".png"))
cm.run("ffmpeg", "-y", "-i", png, "-vf", "scale=1280:720", "-q:v", "2", "out/thumb.jpg")

tags = [h.replace("#", "").strip() for h in job.get("hashtags") or [] if h.strip()]
fontes = " | ".join(f"{t} {u}" for t, u in zip(job.get("fontes") or [], job.get("fontes_url") or []))
CTA_EBOOK = "🎬 Quer criar vídeos com IA no automático? Guia completo + robô grátis: https://datadux.com.br/ebook/guia-ia-videos-automaticos"
descricao = (CTA_EBOOK + "\n\n" + job["youtube_description"] + "\n\n" + "\n".join(marcas) + "\n\n" + AVISO_DESC
             + ("\n\nFontes: Wikipedia (" + fontes + ")" if fontes else "") + "\n\n" + " ".join("#" + x.replace(" ", "") for x in tags[:5]))
res["descricao"] = descricao

if teste:
    res["url"] = "(teste: nao subiu no YouTube; mp4 nos artefatos do Actions)"
elif os.environ.get("SEM_UPLOAD"):
    res["url"] = "(local: sem upload)"
else:
    pub = None if previa else job.get("publicar_em")
    if pub:  # rodou atrasado: horario ja passou (ou quase), publica na hora
        import datetime as dt
        if dt.datetime.fromisoformat(pub.replace("Z", "+00:00")) < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=10):
            print("publicar_em ja passou, publica agora", flush=True)
            pub = None
    res.update(cm.upload("out/longo.mp4", job["title"], descricao, tags, pub,
                         "out/thumb.jpg", nao_listado=previa))
with open("out/longo.json", "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
