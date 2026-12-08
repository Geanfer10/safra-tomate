"""
Importação única: cria no quadro "Revisão de Entressafra – Linha de Polpa" os componentes
da linha de polpa vindos da base de TAG (data/entressafra_importar.json).
Não duplica: pula o que já existe com o mesmo TAG + RG + nome.
O token vem do secret MONDAY_API_TOKEN e nunca é impresso.
"""
import json, os, sys, time, urllib.request

BOARD = os.environ.get("MONDAY_BOARD_ENTRESSAFRA", "18443244869")
ARQ = os.path.join(os.path.dirname(__file__), "..", "data", "entressafra_importar.json")


def api(q, v, token):
    req = urllib.request.Request("https://api.monday.com/v2",
        data=json.dumps({"query": q, "variables": v}).encode(),
        headers={"Authorization": token, "Content-Type": "application/json", "API-Version": "2024-10"})
    with urllib.request.urlopen(req, timeout=120) as r:
        d = json.loads(r.read())
    if d.get("errors"):
        print("ERRO:", "; ".join(e.get("message", "") for e in d["errors"])[:300], file=sys.stderr)
        sys.exit(1)
    return d["data"]


def main():
    token = os.environ.get("MONDAY_API_TOKEN", "")
    if not token:
        sys.exit("secret MONDAY_API_TOKEN não configurado")
    itens = json.load(open(ARQ, encoding="utf-8"))
    existentes, cursor = set(), None
    while True:
        if cursor:
            d = api("query($c:String!){ next_items_page(limit:500,cursor:$c){ cursor items{ name column_values(ids:[\"text_mm9v7rsn\",\"text_mm9vwhzr\"]){ id text } } } }", {"c": cursor}, token)["next_items_page"]
        else:
            d = api("query($b:[ID!]){ boards(ids:$b){ items_page(limit:500){ cursor items{ name column_values(ids:[\"text_mm9v7rsn\",\"text_mm9vwhzr\"]){ id text } } } } }", {"b": [BOARD]}, token)["boards"][0]["items_page"]
        for it in d["items"]:
            cv = {c["id"]: c["text"] or "" for c in it["column_values"]}
            existentes.add((cv.get("text_mm9v7rsn", ""), cv.get("text_mm9vwhzr", ""), it["name"]))
        cursor = d["cursor"]
        if not cursor:
            break
    falta = [i for i in itens if (i["cv"]["text_mm9v7rsn"], i["cv"]["text_mm9vwhzr"], i["n"]) not in existentes]
    print(f"{len(itens)} na base, {len(existentes)} já no quadro, {len(falta)} a criar")
    for k in range(0, len(falta), 20):
        lote = falta[k:k + 20]
        partes, vars_, decl = [], {}, []
        for j, i in enumerate(lote):
            decl += [f"$g{j}:String!", f"$n{j}:String!", f"$c{j}:JSON!"]
            vars_.update({f"g{j}": i["g"], f"n{j}": i["n"], f"c{j}": json.dumps(i["cv"], ensure_ascii=False)})
            partes.append(f"i{j}: create_item(board_id:{BOARD}, group_id:$g{j}, item_name:$n{j}, column_values:$c{j}, create_labels_if_missing:true){{ id }}")
        api("mutation(" + ",".join(decl) + "){" + " ".join(partes) + "}", vars_, token)
        print(f"criados {k + len(lote)}/{len(falta)}")
        time.sleep(2)


if __name__ == "__main__":
    main()
