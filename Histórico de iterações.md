## Histórico de iterações

| Versão | Abordagem | Resultado | Lição |
|---|---|---|---|
| **v1** | Regex + heurística de "linha que termina em R$" sobre `extract_text()` | Desastre: 8 linhas, tudo errado, fila vazia | Texto achatado de PDF não preserva colunas; regex posicional não funciona |
| **v2** | Parser por blocos ancorado em código, ainda sobre texto achatado | 1 linha (IPE-01), pior que v1 | Regex continua frágil; o problema é a extração de texto, não o parser |
| **v3** | Extração por coordenadas (`x0`/`top`) para reconstruir colunas | Não validado (decisão de migrar para LLM) | O caminho seria viável, mas manutenção infinita por fornecedor |
| **v3.0 (LLM)** | LLM com schema Pydantic, validação por página | 168 erros de schema; LLM omitiu campos | Modelo pequeno não segue schema sem exemplo literal; validação por página derruba tudo |
| **v3.1** | Validação item a item + JSON Schema no prompt + few-shot JAT-01 | 95 itens; JAT-02 Grade 2 omitido; página 5 pulada; QUA-45 ausente; SAL-01 com 8 variações | Few-shot funciona; mas LLM omite valor "estranho" e perde contexto de código na página 4 |
| **v3.2** | Few-shot página 4 + "não omita valor estranho" + validação cruzada + `preco_original` + limiar de texto baixo | 94 itens; JAT-02 Grade 2 apareceu; SAL-01 ainda com 8; CAM-01 com falso positivo; página 5 ainda pulada (0 chars) | Validação cruzada precisa de regra melhor; página 5 é imagem, não filtro |
| **v3.3** | Correção de bugs de validação (grade faltando, prioridade `sob_consulta`, diagnóstico de página vazia) | Diagnosticou página 5 como imagem (`chars=0`) | Página 5 precisa de OCR ou visão |
| **v3.4** | Rota de visão do LLM para páginas sem texto | Página 5 entrou (6 itens); JUC-01 Couro virou Grade 4 (deslocamento) | Visão funciona; "—" no meio da linha desloca preços |
| **v3.5** | Few-shot 3 com "—" no meio + validações `SUSPEITO_couro_ausente` e `SUSPEITO_grade4_pode_ser_couro` + rename de colunas para Excel | JUC-01 correto (Couro = 7.350, sem Grade 4); 99 itens; JAT-02 Grade 2 presente; CAM-01 corrigido; ALE-65 promoção; ARD-160 e IPE-01 sob consulta | Few-shot resolve o "—"; mas página 4 ainda troca código (ALE-75/SAL-01); não determinismo na página 5 |


## O que já funciona

| Caso | Como aparece na planilha |
|---|---|
| Correção da edição (CAM-01 couro: 7.940, não 7.490) | `corrigido_edicao`, com `preco_original` = 7.490 |
| Promoção com prazo (ALE-65 Freijó: 1.390 até 31/01/2027) | `promocao_ate_2027-01-31`, `preco_original` = 1.650 |
| "Sob consulta" (IPE-01 couro, ARD-160 laca colorida) | `sob_consulta`, `preco` = null |
| Item que sai de linha (QUA-45 travertino) | `sai_de_linha_em_2027-03-31` |
| Valor suspeito (JAT-02 Grade 2 = 1.389) | `baixa_confianca` / `SUSPEITO_valor_fora_de_faixa` |
| Página-imagem (página 5, lançamentos) | extraída via visão do LLM |
| Coluna "—" no meio da linha (JUC-01 Grade 4) | posição preservada; preço vai para Couro |


## Limitações conhecidas

Documentadas de propósito — o piloto demonstra o conceito, não é produção.

| # | Limitação | Causa | Mitigação atual | Correção estrutural |
|---|---|---|---|---|
| 1 | Página 4 troca código em blocos consecutivos (ALE-75/SAL-01) | LLM perde contexto de "qual código está valendo" | `SUSPEITO_detalhe_em_varios_codigos` (falso positivo em massa) | Pré-processar página 4 em blocos por código |
| 2 | Página 5 não determinística (JUC-01 Couro às vezes ausente) | `temperature=0` não garantiu determinismo na visão | `SUSPEITO_grade_faltando` como rede de segurança | DPI maior ou modelo maior para visão |
| 3 | IPE-03/04 com produto errado ("Módulo chaise" em vez de "Sofá Ipê") | LLM não herda produto em linha de continuação | — | Instrução no prompt ou pós-processamento por código |
| 4 | `SUSPEITO_detalhe_em_varios_codigos` é falso positivo em massa | Acabamentos ("Freijó", "Nogueira") se repetem entre produtos por design | — | Remover ou restringir a regra (só marcar detalhe não-acabamento) |
| 5 | Página 1 polui a aba `Notas` | LLM devolve texto de condições gerais em `notas` | — | Não enviar página 1 ao LLM |

