## 2. Desenho da solução

### 2.1 Princípio

A IA extrai; o humano decide o que é exceção. A IA nunca grava direto no sistema de preço. Ela produz uma proposta de planilha com confiança por campo e uma fila de exceções para conferência humana. O que é simples e de alta confiança passa com amostragem; o que é ambíguo vai para revisão obrigatória.

### 2.2 Arquitetura em 5 etapas

| Etapa | O que acontece | IA faz | Humano faz |
|---|---|---|---|
| 1. Ingestão + classificação | Detecta tipo de PDF, páginas de correção, lançamentos | Classifica documento, detecta páginas-imagem | Confirma se documento é de fornecedor conhecido |
| 2. Extração estruturada | Lê layout variável, junta linhas quebradas, associa código↔produto↔preço | Extrai produto, código, configuração, medidas, variação, preço; devolve confiança por campo + trecho de origem | — |
| 3. Normalização + regras | Aplica correções da edição, promoção com prazo, "sob consulta", IPI, COM (+8%), vigência | Sinaliza "sob consulta", nota de rodapé, promoção com data, correção em outra página | Decide o que vale (ex.: CAM-01 couro = 7.940, não 7.490) |
| 4. Fila de conferência humana | Só o que tem baixa confiança ou regra sensível | Prioriza revisão por risco (preço divergente entre páginas, campo vazio, valor fora de faixa histórica) | Revisa a fila e aprova |
| 5. Carga no destino + auditoria | Planilha/ERP + log de auditoria | — | Valida carga |

### 2.3 Onde entra a conferência humana (obrigatória)

| Caso | Por que vai para humano |
|---|---|
| Divergência entre páginas | Ex.: CAM-01 couro aparece duas vezes com valores diferentes (7.490 na p.2, 7.940 na p.4) |
| "Sob consulta" / "a consultar" / célula vazia | Não vira número; humano decide |
| Promoção com prazo | ALE-65 até 31/01/2027 — humano decide se o pedido está dentro do prazo |
| Item que sai de linha | QUA-45 travertino até 31/03/2027 |
| Correções desta edição | IA aplica a correção e marca a linha original como substituída; humano confirma |
| Valor fora da faixa histórica | Ex.: JAT-02 Grade 2 = 1.389 (provável erro de digitação da tabela); IA sinaliza, não corrige sozinha |

### 2.4 Regras de negócio que a solução precisa codificar

| Regra | Origem na tabela |
|---|---|
| IPI 5% destacado na NF (não entra no preço de tabela) | Condição 1, p.1 |
| COM: preço da Grade 1 + 8% | Condição 5, p.1 |
| Desconto 3% à vista | Condição 4, p.1 |
| Vigência: vale a tabela na data do pedido | Condição 7, p.1 |
| Correções da edição valem sobre o impresso | Seção "Correções desta edição", p.4 |
| Promoção com data limite | ALE-65, p.4 |
| "Sob consulta" não vira número | IPE-01 couro, ARD-160 laca colorida |

### 2.5 Métricas de sucesso do piloto

| Métrica | Meta |
|---|---|
| Acurácia de extração por campo (preço e código) | ≥ 98% |
| Taxa de linhas que vão para revisão humana | ≤ 15% |
| Tempo por tabela | ≤ 1/3 do tempo atual |
| Erros que chegam ao sistema | Zero em preço; divergências resolvidas na fila |
