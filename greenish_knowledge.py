"""Consulta local opcional às bases privadas do OCR Greenish."""
import csv
import re
import sqlite3
import unicodedata
from functools import lru_cache
from pathlib import Path


def normalizar(value):
    text = unicodedata.normalize("NFKD", str(value or "").strip().upper())
    return " ".join("".join(c for c in text if not unicodedata.combining(c)).split())


def _rows(path):
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=4)
def carregar(diretorio):
    base = Path(diretorio)
    cores, nomes = {}, {}
    for row in _rows(base / "cores_greenish.csv"):
        codigo, nome = row.get("codigo", "").strip(), row.get("nome", "").strip()
        if codigo and nome:
            cores.setdefault(codigo, set()).add(nome)
            nomes.setdefault(normalizar(nome), set()).add(codigo)
    return cores, nomes


@lru_cache(maxsize=4)
def _produtos_csv(diretorio):
    base = Path(diretorio)
    path = base / "produtos_ocr.csv"
    if not path.is_file():
        path = base / "produtos_greenish_linx.csv"
    produtos = {}
    for row in _rows(path):
        if row.get("marca", "GREENISH").strip().upper() != "GREENISH":
            continue
        ref, nome = row.get("referencia", "").strip().upper(), row.get("nome", "").strip()
        if ref and nome:
            produtos.setdefault(ref, set()).add(nome)
    return produtos


@lru_cache(maxsize=8192)
def _nomes_produto(diretorio, ref):
    path = Path(diretorio) / "produtos_ocr.sqlite3"
    if path.is_file():
        uri = path.resolve().as_uri() + "?mode=ro"
        with sqlite3.connect(uri, uri=True) as db:
            rows = db.execute(
                "SELECT DISTINCT nome FROM produtos WHERE referencia_busca=? AND marca_busca=?",
                (ref, "GREENISH")).fetchall()
        return tuple(sorted(r[0] for r in rows if r[0]))
    return tuple(sorted(_produtos_csv(diretorio).get(ref, ())))


def enriquecer(ref, cor, diretorio, texto=""):
    """Consulta exata. Os valores lidos permanecem intactos."""
    diretorio = str(diretorio)
    cores, nomes = carregar(diretorio)
    ref, cor = str(ref or "").strip().upper(), str(cor or "").strip()
    produtos_disponiveis = any((Path(diretorio) / f).is_file() for f in
                              ("produtos_ocr.sqlite3", "produtos_ocr.csv",
                               "produtos_greenish_linx.csv"))
    # Restringe nomes de cor às linhas explicitamente identificadas por COR.
    candidatos = set()
    linhas = str(texto or "").splitlines()
    for i, linha in enumerate(linhas):
        tag = re.match(r"^\s*C[O0]R\b\s*[:.=/-]?\s*(.*)$", linha, re.I)
        if not tag:
            continue
        valor = tag.group(1).strip()
        if not valor and i + 1 < len(linhas):
            valor = linhas[i + 1].strip()
        candidatos.update(nomes.get(normalizar(valor), ()))
    return {
        "nomes_produto_catalogo": list(_nomes_produto(diretorio, ref)) if ref else [],
        "cor_descricoes_catalogo": sorted(cores.get(cor, ())),
        "cor_codigos_por_nome": sorted(nomes.get(normalizar(cor), ())),
        "cor_codigo_conhecido": bool(cor and cor in cores),
        "cor_codigos_nome_visual_candidato": sorted(candidatos),
        "base_disponivel": bool(cores and produtos_disponiveis),
    }
