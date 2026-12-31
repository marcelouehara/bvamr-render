"""Beats do longo do BVAMR (31/12/2026, pedido do Marcelo): quebra cada fala do roteiro em telas de ~4 s
com o layout e o objeto de cada uma (motor ritmo/lousa do duxmundi-render, branch ritmo).
Explicar FACIL e SIMPLES: uma ideia por tela, pouca coisa e grande. Objetos 3D do Fluent Emoji (MIT) como imagem principal,
desenho de IA (Cloudflare) so quando nenhum objeto serve.
Modelo: gpt-6.1-sol (cota gratis), secret OPENAI_API_KEY. Uso: beats.gerar(falas_texto) -> [{"narration", "beats"}].
"""
import json
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))
OBJS = sorted(json.load(open(os.path.join(AQUI, "motor", "geo", "objetos3d.json"))))
LOTE = 6

SYS = """Voce monta o VISUAL de um video explicativo longo no estilo caderno (desenho simples, traco de caneta), para o YouTube.
OBJETIVO: explicar de um jeito FACIL e SIMPLES. Cada tela mostra UMA ideia so. Pouca coisa na tela e tudo GRANDE.
Recebe as falas (ja prontas, NAO mude nenhuma palavra) e quebra cada fala em BEATS (telas): pedacos consecutivos da fala, cada um com UMA tela.

RITMO
- Cada beat tem 52 a 70 caracteres de fala (~4 s). Corte por trecho de frase, nunca no meio de um nome ou numero.
- "fala" de cada beat e um trecho EXATO e CONTIGUO; juntando os "fala" na ordem da a fala inteira.
- O TEXTO NA TELA e a PROPRIA frase falada, ENCURTADA (mesmas palavras, sem enrolacao). Ex.: fala "o primeiro dia util e dois ou quatro de janeiro?" -> linhas ["o primeiro dia util", "e 2 ou 4 de janeiro?"]. Numero por extenso vira algarismo. Cada linha e um pedaco que faz sentido SOZINHO (nunca termina em artigo/preposicao, nunca "2027. A" ou "A PERGUNTA" solto).
- Os primeiros 3 beats sao o GANCHO: os mais fortes e variados.

ANTI-REPETICAO (obrigatorio)
- Nunca o mesmo "tipo" em dois beats seguidos. "img_texto" e o tipo base (ate 40% dos beats). "gigante" e "carimbo": no maximo 1 a cada 6 beats cada. "colunas": pelo menos 2 no video (sempre que a fala comparar duas coisas). Nao alterne so dois tipos (A B A B): use todos.
- Nenhum desenho repetido ou parecido; nunca o mesmo texto duas vezes.

IMAGEM DA TELA (um objeto concreto do que a fala diz):
- PRINCIPAL: "objeto" = um nome EXATO da LISTA DE OBJETOS abaixo (imagem 3D pronta). Ex.: fala do calendario -> "spiral calendar"; salario -> "money bag" ou "dollar banknote"; prazo -> "alarm clock".
- SO se nada da lista servir: "desenho" (em INGLES, 2 a 4 palavras, um objeto simples, sem pessoas/rostos/texto), no maximo 1 a cada 4 beats.
- Nunca o mesmo objeto duas vezes no video.

TIPOS (campo "tipo"):
- "img_texto": desenho grande de um lado + 2 ou 3 linhas de texto do outro, entrando uma por vez conforme a fala. {"objeto" (ou "desenho"), "linhas": [{"texto": 2 a 6 palavras, "cor"?: "tinta"|"azul"|"vermelho"|"verde"}] (2 ou 3; vermelho = negativo/erro, verde = certo)}
- "colunas": duas colunas comparando, cada lado se monta quando a fala chega nele. {"titulo"?: 2 a 4 palavras, "a": {"objeto"?, "rotulo": 1 a 3 palavras, "destaque": 1 a 3 palavras, "detalhe"?: 2 a 6 palavras, "ok"?: true|false}, "b": {...}}
- "gigante": UMA palavra gigante (a palavra-chave dita) + legenda curta embaixo. {"palavra": 1 palavra (no maximo 2), "legenda": 4 a 9 palavras}
- "carimbo": desenho com raios girando atras + titulo + carimbo batendo no fim (a conclusao). {"objeto" (ou "desenho"), "titulo": 2 a 5 palavras, "linha2"?: 2 a 6 palavras (vermelho, o erro comum), "carimbo": 2 a 4 palavras curtas, no maximo 22 letras (a regra certa)}
- "pergunta": balao desenhado com a pergunta do espectador. {"texto": ate 8 palavras, "objeto"?}
- "lista": itens entrando um a um com check ou X. {"titulo": curto, "itens": [{"texto": 1 a 4 palavras, "ok": true|false}] (2 a 4), "objeto"?}

IMAGENS: pelo menos 60% dos beats tem "objeto" ou "desenho" (sempre em img_texto e carimbo; nas colunas, um em cada lado quando fizer sentido; em pergunta e lista quando ajudar).
Nunca cite fonte, Wikipedia ou nome de narrador.

LISTA DE OBJETOS: """ + ", ".join(OBJS) + """

Responda JSON: {"falas": [{"narration": fala original, "beats": [{"fala": str, "tipo": str, ...dados...}]}]}"""

_limpa = lambda t: re.sub(r"\W+", "", t.lower())


def _chamar(falas):
    body = {"model": "gpt-6.1-sol", "response_format": {"type": "json_object"},
            "messages": [{"role": "system", "content": SYS}, {"role": "user", "content": json.dumps({"falas": falas}, ensure_ascii=False)}]}
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions", json.dumps(body).encode(),
                                 {"Authorization": "Bearer " + os.environ["OPENAI_API_KEY"], "Content-Type": "application/json"})
    r = json.load(urllib.request.urlopen(req, timeout=600))
    return json.loads(r["choices"][0]["message"]["content"]).get("falas") or []


def _lote(falas):
    """devolve uma lista de beats por fala; tenta 3 vezes ate as falas baterem com o original."""
    melhor = None
    for tent in range(3):
        try:
            out = _chamar(falas)
        except Exception as e:  # noqa: BLE001
            print("beats: chamada falhou:", e, flush=True)
            time.sleep(5)
            continue
        if len(out) != len(falas):
            print("beats: numero de falas errado", len(out), len(falas), flush=True)
            continue
        res, ruins = [], 0
        for f, orig in zip(out, falas):
            bs = [b for b in (f.get("beats") or []) if isinstance(b, dict) and b.get("tipo")]
            for b in bs:
                if b.get("objeto") and b["objeto"] not in OBJS:
                    b.pop("objeto")
            if _limpa(" ".join(str(b.get("fala", "")) for b in bs)) != _limpa(orig):
                ruins += 1
            res.append(bs)
        if melhor is None or ruins < melhor[0]:
            melhor = (ruins, res)
        if ruins == 0:
            break
        print(f"beats: {ruins} fala(s) alterada(s), tentando de novo", flush=True)
    if melhor is None:
        return [[] for _ in falas]  # o motor usa uma tela simples
    return melhor[1]


def gerar(textos):
    lotes = [textos[i:i + LOTE] for i in range(0, len(textos), LOTE)]
    with ThreadPoolExecutor(5) as ex:
        res = [bs for lt in ex.map(_lote, lotes) for bs in lt]
    falas = [{"narration": t, "beats": bs} for t, bs in zip(textos, res)]
    n = sum(len(f["beats"]) for f in falas)
    sem = sum(1 for f in falas if not f["beats"])
    print(f"beats: {n} telas em {len(falas)} falas ({sem} sem beats)", flush=True)
    return falas
