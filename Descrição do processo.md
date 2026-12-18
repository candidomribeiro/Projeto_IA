## 1. Descrição do processo

### 1.1 Quem entrevistar

| Papel | Por que é importante | O que extrair |
|---|---|---|
| Analista/auxiliar que digita hoje | Conhece as "pegadinhas" de cada fornecedor | Onde trava, quanto tempo leva, quais tabelas são piores, como resolve dúvida |
| Comprador / responsável por fornecedores | Recebe o PDF e decide o que é válido | Origem das tabelas, frequência, como identifica vigência, o que faz com "sob consulta" |
| Controle / financeiro | Consome o preço na nota e no custo | Consequência de erro, tolerância, como trata IPI, frete, promoção com prazo |
| Vendedor / comercial | Usa a tabela para orçar cliente | Que informação ele precisa e não tem hoje (ex.: prazo de promoção) |
| TI / quem opera a planilha/ERP | Onde o dado cai depois | Estrutura de destino, campos obrigatórios, chave de produto |
| Fornecedor (1 ou 2) | Entender a variação de formato | Se há padrão, se aceita CSV, com que antecedência manda |

Regra prática: no máximo 6–8 entrevistas de 30–45 min, a maior parte com quem opera. Entrevistar fornecedor só depois de mapear o interno.

### 1.2 O que medir

| Dimensão | O que medir | Por que |
|---|---|---|
| Volume e variedade | Nº de tabelas/mês, nº de fornecedores, nº de formatos distintos (PDF nativo, escaneado, Excel, e-mail); nº de linhas por tabela; % de atualização vs. nova | Dimensiona o esforço e a variação de layout |
| Esforço | Tempo médio de digitação por tabela (cronometrar 3–5 casos reais); tempo de conferência; retrabalho por dúvida | Define a linha de base para medir ganho |
| Qualidade | Taxa de erro atual (amostrar 2–3 meses de tabelas digitadas e conferir contra o PDF); tipos de erro (preço trocado de coluna, linha pulada, promoção tratada como definitiva, "sob consulta" virando número) | Define o que a solução precisa pegar |
| Exceções | Casos como correção em outra página (CAM-01 couro: 7.490 → 7.940), promoção com prazo (ALE-65), item que sai de linha (QUA-45 travertino), "sob consulta" (IPE-01 couro), "*" com nota de rodapé, lançamentos em página separada; quantos aparecem por tabela | Define o esforço de conferência humana e o que o prompt/validação precisa tratar |
| Impacto | Custo de um erro: margem perdida, nota errada, cliente cobrado a menos; frequência de erro que chega ao cliente | Justifica o investimento e prioriza |

### 1.3 Entregável do discovery

Mapa do processo atual (entrada → digitação → conferência → carga no sistema), com tempos e erros por etapa, mais uma lista priorizada de exceções que a solução precisa tratar. Sem essa lista, o piloto vira retrabalho.
