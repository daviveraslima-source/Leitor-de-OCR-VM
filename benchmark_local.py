"""Benchmark local do OCR Greenish. Os gabaritos nunca são enviados ao leitor."""
import argparse
import csv
import json
import os
import tempfile
import time
import unicodedata
from collections import Counter
from pathlib import Path

FIELDS = ("ref", "cor", "nome")


def norm(value):
    value = unicodedata.normalize("NFKC", str(value or ""))
    return " ".join(value.upper().split())


def rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        sample = f.read(4096)
        f.seek(0)
        delimiter = ";" if ";" in sample.splitlines()[0] else ","
        return list(csv.DictReader(f, delimiter=delimiter))


def unique(items, label):
    result = {}
    for row in items:
        key = row["id"].strip()
        if not key or key in result:
            raise ValueError(f"ID vazio ou repetido em {label}: {key}")
        result[key] = row
    return result


def alignment(a, b):
    """Alinhamento Levenshtein, com deleções e inserções explícitas."""
    d = [list(range(len(b) + 1))]
    for i, x in enumerate(a, 1):
        d.append([i] + [0] * len(b))
        for j, y in enumerate(b, 1):
            d[i][j] = min(d[i-1][j] + 1, d[i][j-1] + 1,
                          d[i-1][j-1] + (x != y))
    i, j = len(a), len(b)
    pairs = []
    while i or j:
        if i and j and d[i][j] == d[i-1][j-1] + (a[i-1] != b[j-1]):
            if a[i-1] != b[j-1]:
                pairs.append((a[i-1], b[j-1], i))
            i, j = i-1, j-1
        elif i and d[i][j] == d[i-1][j] + 1:
            pairs.append((a[i-1], "∅", i))
            i -= 1
        else:
            pairs.append(("∅", b[j-1], i + 1))
            j -= 1
    return list(reversed(pairs))


def evaluate(truth, predictions):
    reports = {}
    for scope in ("explicit", "explicit_and_exception"):
        counts = {k: Counter() for k in (*FIELDS, "joint_ref_cor")}
        confusions = Counter()
        for key, gold in truth.items():
            evidence = gold.get("evidencia", "pendente").strip().lower()
            def accepted(field):
                level = gold.get("evidencia_" + field, evidence).strip().lower()
                return level == "explicita" or (
                    scope == "explicit_and_exception" and level == "sem_erro_marcado"
                )
            pred = predictions.get(key, {})
            eligible = {}
            for field in FIELDS:
                # usable_<field>=0 permits partial corrections to stay unscored.
                expected = norm(gold.get(field))
                if not accepted(field) or not expected or gold.get("usable_" + field, "1").strip() == "0":
                    continue
                observed = norm(pred.get(field))
                eligible[field] = (expected, observed)
                counts[field]["total"] += 1
                counts[field]["correct"] += int(expected == observed)
                counts[field]["abstained"] += int(not observed)
                if field == "ref" and observed and expected != observed:
                    confusions.update(alignment(expected, observed))
            if "ref" in eligible and "cor" in eligible:
                counts["joint_ref_cor"]["total"] += 1
                counts["joint_ref_cor"]["correct"] += int(
                    all(a == b for a, b in (eligible["ref"], eligible["cor"])))
                counts["joint_ref_cor"]["abstained"] += int(
                    not eligible["ref"][1] or not eligible["cor"][1])
        reports[scope] = {
            "metrics": {k: {**dict(v), "accuracy": v["correct"]/v["total"]
                             if v["total"] else None} for k, v in counts.items()},
            "ref_confusions": [
                {"expected": a, "observed": b, "position_1based": p, "count": n}
                for (a, b, p), n in confusions.most_common()
            ],
        }
    return reports


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--images", required=True, help="CSV id,image; paths relative to CSV")
    p.add_argument("--truth", required=True, help="CSV id,ref,cor,nome,evidencia")
    p.add_argument("--catalog", help="Optional local catalog JSON with refs and colors")
    p.add_argument("--out", default="benchmark_output")
    args = p.parse_args()
    images = unique(rows(args.images), "images")
    truth = unique(rows(args.truth), "truth")
    if set(images) != set(truth):
        raise ValueError("Os IDs de images e truth devem coincidir")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    catalog = json.loads(Path(args.catalog).read_text("utf-8")) if args.catalog else {}
    refs = set(catalog.get("refs", []))
    colors = catalog.get("colors", {})
    predictions = {}
    timings = []
    # The original app creates its data directory on import.
    with tempfile.TemporaryDirectory() as tmp:
        os.environ["GREENISH_DATA_DIR"] = tmp
        import app as engine
        with (out / "predictions.jsonl").open("w", encoding="utf-8") as log:
            for key, item in images.items():
                image = Path(args.images).resolve().parent / item["image"]
                start, cpu = time.perf_counter(), time.process_time()
                error = None
                try:
                    result = engine.candidates(engine.read_image(image), refs, colors)
                    pred = {"ref": result.get("REF"), "cor": result.get("COR"),
                            "nome": None, "status": result.get("status")}
                except Exception as exc:
                    pred = {"ref": None, "cor": None, "nome": None, "status": "ERROR"}
                    error = str(exc)
                elapsed = time.perf_counter() - start
                cpu_elapsed = time.process_time() - cpu
                predictions[key] = pred
                timings.append(elapsed)
                log.write(json.dumps({"id": key, **pred, "seconds": elapsed,
                                      "python_cpu_seconds": cpu_elapsed,
                                      "error": error}, ensure_ascii=False) + "\n")
                log.flush()
    report = evaluate(truth, predictions)
    report["execution"] = {"snapshots": len(images), "seconds": sum(timings),
                           "catalog_supplied": bool(args.catalog),
                           "name_supported_by_engine": False,
                           "cpu_note": "Python CPU excludes Tesseract subprocesses"}
    (out / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), "utf-8")


if __name__ == "__main__":
    main()
