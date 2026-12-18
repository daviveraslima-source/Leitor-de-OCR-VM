# Bases privadas do OCR

Configure `GREENISH_KNOWLEDGE_DIR` para uma pasta privada com `cores_greenish.csv` e `produtos_ocr.sqlite3`. Na ausência da variável, o leitor procura `ROOT/knowledge`.

O banco SQLite usa índices por referência e nome normalizados. A consulta do leitor filtra a marca GREENISH e abre o banco em modo somente leitura. Se o banco estiver ausente, o leitor aceita `produtos_ocr.csv` ou o CSV anterior `produtos_greenish_linx.csv`.

O objeto `conhecimento` separa nomes e descrições do catálogo dos valores lidos. A busca de nome de cor em texto exige linha iniciada por COR. Referências novas continuam possíveis. Correspondência de catálogo exige evidência visual para aprovação.

Os dados comerciais permanecem no Drive privado. Não faça commit dos CSVs ou do banco. `gerar_base_ocr.py` converte a planilha offline com openpyxl; o leitor usa sqlite3 da biblioteca padrão.

Execute `python -m unittest -v test_greenish_knowledge.py`. Após trocar as bases, reinicie o leitor para limpar os caches. Valide o OCR com imagens inéditas antes de promover a versão.
