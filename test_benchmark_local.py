import unittest
from benchmark_local import alignment, evaluate, norm, unique


class BenchmarkTests(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(norm("  cam  123 "), "CAM 123")

    def test_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            unique([{"id": "a"}, {"id": "a"}], "test")

    def test_character_confusion(self):
        self.assertEqual(alignment("CAM105", "CAM1O5"), [("0", "O", 5)])

    def test_missing_prediction_counts_as_abstention(self):
        gold = {"a": {"ref": "CAM123", "cor": "1107", "nome": "CAMISA",
                      "evidencia": "explicita"}}
        m = evaluate(gold, {})["explicit"]["metrics"]
        self.assertEqual(m["ref"]["total"], 1)
        self.assertEqual(m["ref"]["abstained"], 1)
        self.assertEqual(m["joint_ref_cor"]["correct"], 0)

    def test_exception_and_partial_evidence(self):
        gold = {"a": {"ref": "CAM123", "cor": "1107", "nome": "CAMISA",
                      "evidencia": "sem_erro_marcado", "evidencia_nome": "explicita"}}
        p = {"a": {"ref": "CAM123", "cor": "1107", "nome": "CAMISA"}}
        report = evaluate(gold, p)
        self.assertIsNone(report["explicit"]["metrics"]["ref"]["accuracy"])
        self.assertEqual(report["explicit"]["metrics"]["nome"]["accuracy"], 1)
        self.assertEqual(report["explicit_and_exception"]["metrics"]["joint_ref_cor"]["accuracy"], 1)


if __name__ == "__main__":
    unittest.main()
