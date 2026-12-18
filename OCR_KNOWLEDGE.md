# Bases privadas do OCR

O leitor consulta opcionalmente dois CSVs UTF-8 no diretório `GREENISH_KNOWLEDGE_DIR` ou, por padrão, em `ROOT/knowledge`.

- `cores_greenish.csv`: colunas codigo,nome,grupo,pagina,tipo. Códigos são texto. Preservar exceções e zeros à esquerda.
- `produtos_greenish_linx.csv`: colunas referencia,nome,linha,grupo,subgrupo.

Os arquivos são mantidos no Drive privado da Greenish, na pasta OCR - Bases CSV de cores e produtos - 2026-12-18. Baixe-os por um canal autenticado e configure o diretório no ambiente de execução. Não faça commit de dados comerciais ou credenciais.

O objeto `conhecimento` retornado pela leitura contém descrições de cor e nomes de produto encontrados por correspondência exata. A busca de nome de cor em texto exige linha iniciada por COR. As sugestões são separadas da REF e COR lidas. Uma referência nova permanece possível. O nome de produto do catálogo não equivale a nome lido visualmente.

O CSV referencias_vm.csv é material de apoio. Não deve ser usado como lista obrigatória. Algumas propostas de nome exigem revisão da marca.

Execute `python -m unittest -v test_greenish_knowledge.py` com as bases privadas em `ocr_knowledge/` para testar o catálogo real. Para produção, valide a disponibilidade das bases e execute um benchmark com imagens inéditas antes de promover a versão.
