# Benchmark local do leitor Greenish

O script benchmark_local.py executa o leitor original app.py sobre imagens locais e compara as saídas com uma tabela privada. Não envie imagens, catálogo ou gabaritos ao repositório público.

## Preparação

Instale as dependências do projeto e o executável Tesseract OCR no sistema. Confirme que `tesseract --version` funciona. Instale os dados de idioma utilizados pela configuração local do Tesseract. Use uma cópia local deste branch.

Crie dois CSVs UTF-8, separados por vírgula ou ponto e vírgula.

- imagens.csv: id,image. O caminho da imagem é relativo ao CSV.
- gabarito.csv: id,ref,cor,nome,evidencia. Use evidencia=explicita para campo conferido individualmente, sem_erro_marcado para aceitação por exceção e pendente para itens não confirmados. Os campos usable_ref, usable_cor e usable_nome opcionais aceitam 0 para excluir somente aquele campo ainda não confirmado.

Os IDs devem coincidir e ser únicos. Não coloque gabaritos nos nomes dos arquivos. Um catálogo local opcional segue o formato do app, com refs e colors. O leitor original pode usar o catálogo para ordenar candidatos. Registre a versão do catálogo ao comparar execuções.

## Execução

    python benchmark_local.py --images privado/imagens.csv --truth privado/gabarito.csv --out privado/resultado
    python benchmark_local.py --images privado/imagens.csv --truth privado/gabarito.csv --catalog privado/catalog.json --out privado/resultado_catalogo

Os arquivos predictions.jsonl e summary.json registram leituras, erros, tempo e métricas. As métricas separam evidência explícita e aceitação por exceção. Acurácia usa todos os campos avaliáveis, inclusive abstenções. Confusões de REF são alinhadas por distância de edição e dependem do alinhamento escolhido. A posição se refere ao texto esperado. O nome do produto não é produzido pelo leitor original e aparece como abstenção.

## Limites

O ensaio avalia snapshots fornecidos, sem medir a detecção de etiquetas ao longo do vídeo, omissões, FPS ou estabilidade entre quadros. O tempo de CPU registrado é apenas do processo Python e exclui subprocessos do Tesseract. A memória não é medida. A comparação REF + COR é textual e estrita após normalização de espaços e caixa. Cores escritas por extenso e códigos exigem uma tabela oficial de equivalência para comparação semântica. Uma leitura incorreta não vira aprovação automática neste ensaio.

Para avaliar generalização, reserve vídeos e etiquetas físicas não usados no ajuste. Registros sem erro marcado têm evidência mais fraca que gabaritos individuais. Quadros da mesma etiqueta e possíveis repetições devem permanecer no mesmo grupo. Não use o teste para ajustar o leitor e depois divulgar a mesma métrica como independente.

## Consolidação dos vídeos

Exporte a aba Consolidado da planilha privada como CSV UTF-8. Prepare um CSV id,image associando cada item ao quadro correto, por exemplo v1-01. Os caminhos relativos são resolvidos a partir do CSV do mapa. O mapa deve incluir todos os IDs, inclusive pendentes. Mantenha os arquivos fora do Git.

    python prepare_consolidado.py --consolidado consolidado.csv --mapa privado/mapa.csv --out privado/preparado
    python benchmark_local.py --images privado/preparado/imagens.csv --truth privado/preparado/gabarito.csv --out privado/resultado
    python -m unittest test_benchmark_local.py

Revise as evidências por campo antes de usar os resultados. O preparador trata a correção do nome do item v2-08 como explícita e os demais campos desse item como aceitos por exceção. Outros registros podem exigir ajustes no gabarito gerado. O CSV original e as imagens devem permanecer privados. Os testes unitários cobrem as métricas e não substituem um ensaio com imagens.
