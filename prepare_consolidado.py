"""Converte a aba Consolidado exportada em CSV e um mapa privado de imagens."""
import argparse
import csv
from pathlib import Path
from benchmark_local import rows, unique


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--consolidado", required=True)
    p.add_argument("--mapa", required=True, help="CSV id,image; id no formato v1-01")
    p.add_argument("--out", required=True)
    a = p.parse_args()
    records = rows(a.consolidado)
    image_map = unique(rows(a.mapa), "mapa")
    truth = []
    for r in records:
        key = f"v{int(r['Vídeo'])}-{int(r['Item']):02}"
        evidence = r["Evidência"].strip().lower()
        if evidence not in ("explicita", "sem_erro_marcado", "pendente"):
            raise ValueError(f"Evidência desconhecida: {key}: {evidence}")
        item = {"id": key, "ref": r["REF"], "cor": r["COR"],
                "nome": r["Nome"], "evidencia": evidence}
        if key == "v2-08" and evidence == "explicita":
            item.update(evidencia_ref="sem_erro_marcado",
                        evidencia_cor="sem_erro_marcado", evidencia_nome="explicita")
        truth.append(item)
    unique(truth, "consolidado")
    ids = {r["id"] for r in truth}
    if ids != set(image_map):
        raise ValueError("O mapa deve conter exatamente os IDs do consolidado")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    fields = ["id", "ref", "cor", "nome", "evidencia",
              "evidencia_ref", "evidencia_cor", "evidencia_nome"]
    with (out / "gabarito.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in truth:
            for field in ("ref", "cor", "nome"):
                r.setdefault("evidencia_" + field, r["evidencia"])
            w.writerow(r)
    with (out / "imagens.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["id", "image"], extrasaction="ignore")
        w.writeheader()
        for key in sorted(ids):
            image = Path(a.mapa).resolve().parent / image_map[key]["image"]
            if not image.is_file():
                raise FileNotFoundError(f"Imagem não encontrada: {key}: {image}")
            w.writerow({"id": key, "image": str(image.resolve())})


if __name__ == "__main__":
    main()
