"""Converte a planilha Linx em CSV e SQLite para consulta OCR."""
import argparse
import csv
import sqlite3
import unicodedata
from pathlib import Path

from openpyxl import load_workbook


def chave(value, acentos=False):
    s = str(value or "").strip().upper()
    if acentos:
        s = "".join(c for c in unicodedata.normalize("NFKD", s)
                    if not unicodedata.combining(c))
    return " ".join(s.split()) if acentos else s


def main():
    p = argparse.ArgumentParser()
    p.add_argument("entrada")
    p.add_argument("saida")
    args = p.parse_args()
    out = Path(args.saida)
    out.mkdir(parents=True, exist_ok=True)
    csv_path = out / "produtos_ocr.csv"
    db_path = out / "produtos_ocr.sqlite3"
    if csv_path.exists() or db_path.exists():
        raise SystemExit("A saída já existe. Escolha outra pasta.")
    wb = load_workbook(args.entrada, read_only=True, data_only=True)
    ws = wb["Linx Reshop"]
    rows = ws.iter_rows(values_only=True)
    header = next(rows)
    expected = ["Código", "Descrição", "Categoria 4", "Categoria 1",
                "Categoria 2", "Categoria 3"]
    indexes = [header.index(h) for h in expected]
    db = sqlite3.connect(db_path)
    db.execute("""CREATE TABLE produtos (
        id INTEGER PRIMARY KEY, referencia TEXT NOT NULL, nome TEXT NOT NULL,
        marca TEXT NOT NULL, linha TEXT NOT NULL, grupo TEXT NOT NULL,
        subgrupo TEXT NOT NULL, referencia_busca TEXT NOT NULL,
        nome_busca TEXT NOT NULL, marca_busca TEXT NOT NULL)""")
    n = 0
    with csv_path.open("w", encoding="utf-8", newline="") as f, db:
        writer = csv.writer(f)
        writer.writerow(["referencia", "nome", "marca", "linha", "grupo", "subgrupo"])
        batch = []
        for row in rows:
            vals = [str(row[i] if i < len(row) and row[i] is not None else "").strip()
                    for i in indexes]
            if not any(vals):
                continue
            ref, nome, marca, linha, grupo, subgrupo = vals
            writer.writerow(vals)
            batch.append((*vals, chave(ref), chave(nome, True), chave(marca)))
            n += 1
            if len(batch) >= 1000:
                db.executemany("""INSERT INTO produtos
                    (referencia,nome,marca,linha,grupo,subgrupo,
                     referencia_busca,nome_busca,marca_busca)
                    VALUES (?,?,?,?,?,?,?,?,?)""", batch)
                batch.clear()
        if batch:
            db.executemany("""INSERT INTO produtos
                (referencia,nome,marca,linha,grupo,subgrupo,
                 referencia_busca,nome_busca,marca_busca)
                VALUES (?,?,?,?,?,?,?,?,?)""", batch)
        db.execute("CREATE INDEX idx_ref ON produtos(referencia_busca, marca_busca)")
        db.execute("CREATE INDEX idx_nome ON produtos(nome_busca, marca_busca)")
    db.close()
    wb.close()
    print(f"{n} registros exportados")


if __name__ == "__main__":
    main()
