"""
Importação única (refeita): monta o quadro "Revisão de Entressafra – Linha de Polpa" no formato
equipamento (TAG pai) como elemento e componentes (TAG filho) como subelementos.
Apaga os elementos que existirem no quadro antes de criar. Lista vem de data/entressafra_importar.json,
conferida pelo Gean na página de análise. O token vem do secret MONDAY_API_TOKEN e nunca é impresso.
"""
import json, os, sys, time, urllib.request

BOARD = "18443244869"
ARQ = os.path.join(os.path.dirname(__file__), "..", "data", "entressafra_importar.json")


def api(q, v, token):
    for tentativa in range(4):
        req = urllib.request.Request("https://api.monday.com/v2",
            data=json.dumps({"query": q, "variables": v}).encode(),
            headers={"Authorization": token, "Content-Type": "application/json", "API-Version": "2024-10"})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                d = json.loads(r.read())
        except Exception as e:
            print("falha de rede, tentando de novo", type(e).__name__); time.sleep(10); continue
        if d.get("errors"):
            msg = "; ".join(e.get("message", "") for e in d["errors"])[:300]
            if "complexity" in msg.lower() or "rate" in msg.lower():
                print("limite da API, aguardando"); time.sleep(30); continue
            sys.exit("ERRO: " + msg)
        return d["data"]
    sys.exit("ERRO: API não respondeu")


def main():
    token = os.environ.get("MONDAY_API_TOKEN", "") or sys.exit("secret MONDAY_API_TOKEN não configurado")
    # 1) apaga o que existe
    while True:
        its = api("query($b:[ID!]){ boards(ids:$b){ items_page(limit:100){ items{ id } } } }", {"b": [BOARD]}, token)["boards"][0]["items_page"]["items"]
        if not its:
            break
        for k in range(0, len(its), 25):
            api("mutation{" + " ".join(f"d{j}: delete_item(item_id:{i['id']}){{ id }}" for j, i in enumerate(its[k:k + 25])) + "}", {}, token)
        print(f"apagados {len(its)}"); time.sleep(2)
    # 2) cria equipamentos e componentes
    eqs = json.load(open(ARQ, encoding="utf-8"))
    for n, e in enumerate(eqs, 1):
        pai = api("mutation($g:String!,$n:String!,$c:JSON!){ create_item(board_id:" + BOARD + ", group_id:$g, item_name:$n, column_values:$c, create_labels_if_missing:true){ id } }",
                  {"g": e["g"], "n": e["n"], "c": json.dumps(e["cv"], ensure_ascii=False)}, token)["create_item"]["id"]
        subs = e["subs"]
        for k in range(0, len(subs), 15):
            lote, decl, partes, vs = subs[k:k + 15], [], [], {}
            for j, s in enumerate(lote):
                decl += [f"$n{j}:String!", f"$c{j}:JSON!"]
                vs.update({f"n{j}": s["n"], f"c{j}": json.dumps(s["cv"], ensure_ascii=False)})
                partes.append(f"s{j}: create_subitem(parent_item_id:{pai}, item_name:$n{j}, column_values:$c{j}, create_labels_if_missing:true){{ id }}")
            api("mutation(" + ",".join(decl) + "){" + " ".join(partes) + "}", vs, token)
            time.sleep(1)
        print(f"{n}/{len(eqs)} {e['cv']['text_mm9v7rsn']}: {len(subs)} componentes")


if __name__ == "__main__":
    main()
