# Projeto_IA
Um pequeno projeto de IA que lê arquivos pdf e o transforma em plailha

# Extração de tabelas de preço de fornecedores (protótipo)

Pipeline que lê tabelas de preço em PDF de fornecedores de móveis — cada um
com layout próprio — e gera uma planilha estruturada com produto, variação e
preço, mais uma fila de conferência humana para os casos ambíguos.

## Como rodar

```bash
# caso não tenha as dependências externas, chamar:
#pip install pdfplumber pandas openpyxl pydantic openai

export OPENAI_API_KEY="sk-..."        # Windows: set OPENAI_API_KEY=...
python extrator_llm.py Case_IA_Tabela_de_Precos_Exemplo.pdf saida.xlsx

#algumas outras opções de uso:
python extrator_llm.py <pdf> <saida.xlsx> --pagina 5 --debug   # só uma página, com JSON bruto
python extrator_llm.py <pdf> <saida.xlsx> --modelo gpt-4o-mini --dpi 150


#O que o pipeline faz:

PDF
 ├─ página com texto nativo (chars > 0) → pdfplumber → LLM (texto)
 └─ página sem texto (chars == 0)       → renderiza PNG → LLM (visão)
        │
        ▼
   JSON validado por schema Pydantic
        │
        ▼
   Regras de negócio determinísticas
   (correção da edição, promoção com prazo, "sob consulta", sai de linha)
        │
        ▼
   Planilha: Preços | Fila de conferência | Notas | Resumo
   
