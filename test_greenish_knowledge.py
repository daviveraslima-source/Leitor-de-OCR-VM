import tempfile
import sqlite3
import unittest
from pathlib import Path
from greenish_knowledge import enriquecer


class KnowledgeTests(unittest.TestCase):
    def test_sqlite_indexed_lookup(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "cores_greenish.csv").write_text("codigo,nome\n2000,PRETO\n", encoding="utf-8")
            with sqlite3.connect(p / "produtos_ocr.sqlite3") as db:
                db.execute("CREATE TABLE produtos (referencia_busca TEXT, marca_busca TEXT, nome TEXT)")
                db.executemany("INSERT INTO produtos VALUES (?,?,?)", [
                    ("CAM123", "GREENISH", "CAMISETA TESTE"),
                    ("CAM123", "OUTRA", "OUTRO PRODUTO")])
                db.execute("CREATE INDEX idx_ref ON produtos(referencia_busca,marca_busca)")
            result = enriquecer("cam123", "2000", d)
            self.assertEqual(result["nomes_produto_catalogo"], ["CAMISETA TESTE"])
            self.assertTrue(result["base_disponivel"])

    def test_lookup_and_ambiguity(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "cores_greenish.csv").write_text(
                "codigo,nome\n1107,OFF WHITE\n1111,OFF WHITE\n2000,PRETO\n", encoding="utf-8")
            (p / "produtos_greenish_linx.csv").write_text(
                "referencia,nome\nCAM123,CAMISETA TESTE\n", encoding="utf-8")
            result = enriquecer("cam123", "off white", d)
            self.assertEqual(result["nomes_produto_catalogo"], ["CAMISETA TESTE"])
            self.assertEqual(result["cor_codigos_por_nome"], ["1107", "1111"])
            visual = enriquecer("CAM123", None, d, "NOME PRETO\nCOR: OFF WHITE")
            self.assertEqual(visual["cor_codigos_nome_visual_candidato"], ["1107", "1111"])
            self.assertTrue(enriquecer("NOVA", "2000", d)["cor_codigo_conhecido"])
            self.assertEqual(enriquecer("NOVA", "9999", d)["nomes_produto_catalogo"], [])

    def test_real_bases(self):
        p = Path(__file__).parent / "ocr_knowledge"
        if not p.is_dir():
            self.skipTest("Bases privadas ausentes")
        result = enriquecer("CAMV0102508", "PRETO", str(p))
        self.assertIn("CAMISETA GLOBAL WINDS", result["nomes_produto_catalogo"])
        self.assertIn("2000", result["cor_codigos_por_nome"])


if __name__ == "__main__":
    unittest.main()
