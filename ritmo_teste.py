"""TESTE do longo do BVAMR no modo RITMO (31/12/2026, pedido do Marcelo): tela mudando a cada ~2 s.
Nao sobe no YouTube: so gera out/ritmo.mp4. Motor: duxmundi-render (branch ritmo) em motor/ ou env MOTOR.
JOB (env JSON ou arquivo em JOB_FILE): {"id", "title", "fontes": [urls], "falas": [{"narration", "beats": [...]}]}
Voz: FISH_VOICE (a do canal) no s2.1-pro-free.
"""
import json
import os
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor

os.environ.setdefault("MARCA", "bvamr")
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.environ.get("MOTOR") or os.path.join(AQUI, "motor"))
import comum as cm  # noqa: E402
import geo_hf as g  # noqa: E402
import ritmo  # noqa: E402

job = json.load(open(os.environ["JOB_FILE"])) if os.environ.get("JOB_FILE") else json.loads(os.environ["JOB"])
VOZ = os.environ.get("FISH_VOICE", "")
for p in ("work", "out"):
    os.makedirs(p, exist_ok=True)
PROJ = os.path.abspath("work/ritmo")
shutil.rmtree(PROJ, ignore_errors=True)
os.makedirs(f"{PROJ}/assets/audio", exist_ok=True)
falas = job["falas"]
if os.environ.get("VOZ_MUDA"):  # so para conferir o visual na maquina: silencio com a duracao estimada da fala
    for i, f in enumerate(falas):
        cm.run("ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", f"{len(f['narration']) / 14.5:.2f}", f"{PROJ}/assets/audio/f{i:02d}.mp3")
else:
  with ThreadPoolExecutor(3) as ex:
    list(ex.map(lambda ic: cm.fish(ic[1]["narration"], f"{PROJ}/assets/audio/f{ic[0]:02d}.mp3", VOZ), enumerate(falas)))
duracoes = [round(cm.dur(f"{PROJ}/assets/audio/f{i:02d}.mp3"), 2) for i in range(len(falas))]
total, tipos, ncortes = ritmo.montar(PROJ, falas, duracoes, fontes=job.get("fontes_fotos") or [])
res = {"id": job.get("id"), "title": job.get("title"), "duracao": round(total, 1), "cortes": ncortes + 1,
       "seg_por_corte": round(total / (ncortes + 1), 2), "tipos": {t: tipos.count(t) for t in sorted(set(tipos))}}
print("projeto ok", json.dumps(res, ensure_ascii=False), flush=True)
cm.run(*cm.HF, "render", PROJ, "-o", os.path.abspath("work/anim.mp4"), "--crf", "20", "--quiet", quiet=False)
cm.mixar("work/anim.mp4", "out/ritmo.mp4", total, musica=os.path.join(AQUI, "assets", "trilha.mp3"), vol=0.08)
with open("out/ritmo.json", "w") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False))
