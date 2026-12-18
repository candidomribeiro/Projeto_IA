# extrator_llm.py  (v3.5)
# Uso: python extrator_llm.py Case_IA_Tabela_de_Precos_Exemplo.pdf saida.xlsx
# Opções: --pagina N (repetível), --debug, --modelo gpt-4o-mini, --dpi 150

import os, re, json, sys, argparse, base64
from io import BytesIO
import pdfplumber
import pandas as pd
from typing import Literal, Optional
from pydantic import BaseModel, Field, ValidationError

Variacao = Literal["Grade 1", "Grade 2", "Grade 3", "Grade 4", "Couro", "Outra"]

class ItemPreco(BaseModel):
    codigo: str
    produto: str
    configuracao: Optional[str] = None
    medidas_cm: Optional[str] = None
    variacao: Variacao
    variacao_detalhe: Optional[str] = None
    preco: Optional[float] = None
    preco_original: Optional[float] = None
    sob_consulta: bool = False
    pagina: Optional[int] = None
    trecho_origem: str = ""
    confianca: float = 1.0

MODELO = os.getenv("MODELO", "gpt-4o-mini")
DPI_PADRAO = 150

FEW_SHOT = """EXEMPLO 1 — estofados (5 itens por linha de produto):
ENTRADA:
JAT-01 Sofá Jatobá Molas ensacadas; pés em madeira 2 lugares 180 × 95 × 80 9.870,00 10.540,00 11.620,00 12.380,00 15.900,00
SAÍDA:
{"itens":[
 {"codigo":"JAT-01","produto":"Sofá Jatobá","configuracao":"2 lugares","medidas_cm":"180 × 95 × 80","variacao":"Grade 1","variacao_detalhe":null,"preco":9870.0,"sob_consulta":false,"trecho_origem":"JAT-01 ... 9.870,00","confianca":0.99},
 {"codigo":"JAT-01","produto":"Sofá Jatobá","configuracao":"2 lugares","medidas_cm":"180 × 95 × 80","variacao":"Grade 2","variacao_detalhe":null,"preco":10540.0,"sob_consulta":false,"trecho_origem":"JAT-01 ... 10.540,00","confianca":0.99},
 {"codigo":"JAT-01","produto":"Sofá Jatobá","configuracao":"2 lugares","medidas_cm":"180 × 95 × 80","variacao":"Grade 3","variacao_detalhe":null,"preco":11620.0,"sob_consulta":false,"trecho_origem":"JAT-01 ... 11.620,00","confianca":0.99},
 {"codigo":"JAT-01","produto":"Sofá Jatobá","configuracao":"2 lugares","medidas_cm":"180 × 95 × 80","variacao":"Grade 4","variacao_detalhe":null,"preco":12380.0,"sob_consulta":false,"trecho_origem":"JAT-01 ... 12.380,00","confianca":0.99},
 {"codigo":"JAT-01","produto":"Sofá Jatobá","configuracao":"2 lugares","medidas_cm":"180 × 95 × 80","variacao":"Couro","variacao_detalhe":null,"preco":15900.0,"sob_consulta":false,"trecho_origem":"JAT-01 ... 15.900,00","confianca":0.99}
],"notas":[]}

EXEMPLO 2 — página 4 (bloco por código; herda código até novo código aparecer):
ENTRADA:
BAS-180 · 180 × 90 × 76 cm
Freijó R$ 6.850,00
Nogueira R$ 7.320,00
Laca off-white R$ 6.240,00
BAS-220 · 220 × 100 × 76 cm
Freijó R$ 8.190,00
SAÍDA:
{"itens":[
 {"codigo":"BAS-180","produto":"Mesa de jantar Basalto","configuracao":null,"medidas_cm":"180 × 90 × 76","variacao":"Outra","variacao_detalhe":"Freijó","preco":6850.0,"sob_consulta":false,"trecho_origem":"Freijó R$ 6.850,00","confianca":0.99},
 {"codigo":"BAS-180","produto":"Mesa de jantar Basalto","configuracao":null,"medidas_cm":"180 × 90 × 76","variacao":"Outra","variacao_detalhe":"Nogueira","preco":7320.0,"sob_consulta":false,"trecho_origem":"Nogueira R$ 7.320,00","confianca":0.99},
 {"codigo":"BAS-180","produto":"Mesa de jantar Basalto","configuracao":null,"medidas_cm":"180 × 90 × 76","variacao":"Outra","variacao_detalhe":"Laca off-white","preco":6240.0,"sob_consulta":false,"trecho_origem":"Laca off-white R$ 6.240,00","confianca":0.99},
 {"codigo":"BAS-220","produto":"Mesa de jantar Basalto","configuracao":null,"medidas_cm":"220 × 100 × 76","variacao":"Outra","variacao_detalhe":"Freijó","preco":8190.0,"sob_consulta":false,"trecho_origem":"Freijó R$ 8.190,00","confianca":0.99}
],"notas":[]}

EXEMPLO 3 — "—" no meio da linha: a posição da coluna é preservada:
ENTRADA:
JUC-01 Poltrona Juçara 80 × 85 × 90 5.290,00 5.640,00 6.180,00 — 7.350,00
(colunas: Grade 1 | Grade 2 | Grade 3 | Grade 4 | Couro)
SAÍDA:
{"itens":[
 {"codigo":"JUC-01","produto":"Poltrona Juçara","configuracao":null,"medidas_cm":"80 × 85 × 90","variacao":"Grade 1","variacao_detalhe":null,"preco":5290.0,"sob_consulta":false,"trecho_origem":"Grade 1 5.290,00","confianca":0.99},
 {"codigo":"JUC-01","produto":"Poltrona Juçara","configuracao":null,"medidas_cm":"80 × 85 × 90","variacao":"Grade 2","variacao_detalhe":null,"preco":5640.0,"sob_consulta":false,"trecho_origem":"Grade 2 5.640,00","confianca":0.99},
 {"codigo":"JUC-01","produto":"Poltrona Juçara","configuracao":null,"medidas_cm":"80 × 85 × 90","variacao":"Grade 3","variacao_detalhe":null,"preco":6180.0,"sob_consulta":false,"trecho_origem":"Grade 3 6.180,00","confianca":0.99},
 {"codigo":"JUC-01","produto":"Poltrona Juçara","configuracao":null,"medidas_cm":"80 × 85 × 90","variacao":"Couro","variacao_detalhe":null,"preco":7350.0,"sob_consulta":false,"trecho_origem":"Couro 7.350,00","confianca":0.99}
],"notas":[]}
ATENÇÃO: Grade 4 NÃO aparece (é "—"); o 7.350,00 é Couro, NÃO Grade 4.
"""

PROMPT_SISTEMA = f"""Você extrai tabelas de preço de fornecedores de móveis.

REGRAS GERAIS:
- Extraia APENAS o que está escrito. Não corrija valores, não invente preços.
- Cada célula de preço é um item SEPARADO, com sua própria "variacao".
- "produto" é OBRIGATÓRIO em TODOS os itens.
- Se a célula disser "sob consulta"/"a consulta"/vazia: sob_consulta=true e preco=null.
- Se a célula tiver "—" ou "-": NÃO gere item para aquela variação.
- Ignore notas de rodapé, cabeçalhos e rodapés; coloque em "notas".
- Se houver "Correções desta edição", NÃO trate como produto; coloque o texto em "notas".
- Preencha "trecho_origem" com o texto exato de onde o item saiu.
- Preencha "confianca" de 0 a 1.
- NÃO inclua "pagina" nos itens; o código preenche.
- Se a página não tiver tabela de preços, retorne {{"pagina": N, "itens": [], "notas": []}}.

COLUNAS E "—" (MUITO IMPORTANTE):
- As colunas de estofados são SEMPRE, nesta ordem: Grade 1, Grade 2, Grade 3, Grade 4, Couro.
- Um "—" ou "-" OCUPA a posição da coluna. O preço seguinte pertence à PRÓXIMA coluna, não à coluna do "—".
- Exemplo: "5.290,00 5.640,00 6.180,00 — 7.350,00" significa:
  Grade 1=5.290, Grade 2=5.640, Grade 3=6.180, Grade 4=—, Couro=7.350.
- NÃO desloque os preços para preencher o "—". NÃO atribua o preço do Couro à Grade 4.
- Se um "—" aparecer no meio, pule aquela grade e continue a partir da próxima coluna.

HERANÇA DE CÓDIGO E PRODUTO (MUITO IMPORTANTE):
- Na página 4 (mesas/cadeiras/aparadores), cada bloco começa com "CÓDIGO · medidas".
- Enquanto um novo código não aparecer, TODAS as linhas de preço seguintes pertencem a esse código.
- NUNCA atribua uma variação a um código diferente do bloco em que ela aparece.
- Se um código novo aparecer, troque o código E o produto para as linhas seguintes.
- Para estofados, linhas de continuação (sem nome de produto) herdam o produto do código anterior.
- ATENÇÃO: se um bloco de código novo começa (ex.: "ALE-75 · Assento a 75 cm"),
  TODAS as linhas seguintes (Freijó, Preto fosco) são desse código, NÃO do anterior.

NÃO OMITA VALOR ESTRANHO:
- Se um valor parecer estranho, NÃO omita. Emita com confianca menor (0.5).

VARIACAO:
- Para estofados: "Grade 1", "Grade 2", "Grade 3", "Grade 4" ou "Couro".
- Para mesas/cadeiras/aparadores: variacao="Outra", variacao_detalhe com o texto da variação.

{FEW_SHOT}

Retorne SOMENTE JSON válido no formato dos exemplos."""

# ---------- extração de texto e imagem ----------

def texto_pagina(pdf, i):
    txt = pdf.pages[i].extract_text() or ""
    txt = re.sub(r"Oficina Modelo Móveis.*?\n", "", txt)
    txt = re.sub(r"Documento fictício.*?\n", "", txt)
    return txt.strip()

def pagina_para_base64(pdf, i, dpi=DPI_PADRAO):
    img = pdf.pages[i].to_image(resolution=dpi)
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("ascii")

def chamar_llm_texto(texto, pagina_num, modelo):
    from openai import OpenAI
    client = OpenAI()
    resp = client.chat.completions.create(
        model=modelo, temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": f"Página {pagina_num}. Texto:\n\n{texto}\n\n"
             f"Retorne SOMENTE o JSON no formato dos exemplos."},
        ],
    )
    return json.loads(resp.choices[0].message.content)

def chamar_llm_visao(pdf, i, pagina_num, modelo, dpi=DPI_PADRAO):
    from openai import OpenAI
    client = OpenAI()
    b64 = pagina_para_base64(pdf, i, dpi)
    resp = client.chat.completions.create(
        model=modelo, temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": PROMPT_SISTEMA},
            {"role": "user", "content": [
                {"type": "text",
                 "text": f"Página {pagina_num} (imagem). Extraia os itens conforme o schema. "
                         f"Lembre: as colunas são Grade 1, Grade 2, Grade 3, Grade 4, Couro; "
                         f"um '—' ocupa a posição da coluna."},
                {"type": "image_url",
                 "image_url": {"url": f"data:image/png;base64,{b64}"}},
            ]},
        ],
    )
    return json.loads(resp.choices[0].message.content)

# ---------- validação ----------

def validar_item(bruto, pagina_num):
    bruto = dict(bruto)
    bruto["pagina"] = pagina_num
    if isinstance(bruto.get("preco"), str):
        s = bruto["preco"].replace("R$", "").replace(".", "").replace(",", ".").strip()
        try:
            bruto["preco"] = float(s)
        except ValueError:
            bruto["preco"] = None
    if not bruto.get("variacao"):
        det = (bruto.get("variacao_detalhe") or "").lower()
        for g in ("grade 1", "grade 2", "grade 3", "grade 4", "couro"):
            if g in det:
                bruto["variacao"] = g.title() if g != "couro" else "Couro"
                break
        else:
            bruto["variacao"] = "Outra"
    bruto.setdefault("preco_original", bruto.get("preco"))
    try:
        return ItemPreco(**bruto).model_dump()
    except ValidationError as e:
        print(f"  [pág {pagina_num}] item descartado: {e.errors()[0]['loc']} — {e.errors()[0]['msg']}")
        return None

def extrair(pdf_path, paginas_alvo=None, debug=False, modelo=MODELO, dpi=DPI_PADRAO):
    itens, notas, descartados = [], [], 0
    with pdfplumber.open(pdf_path) as pdf:
        total = len(pdf.pages)
        for i in range(total):
            if paginas_alvo and (i + 1) not in paginas_alvo:
                continue
            txt = texto_pagina(pdf, i)
            if len(txt) < 10:
                print(f"[pág {i+1}/{total}] sem texto — usando visão do LLM (dpi={dpi})")
                bruto = chamar_llm_visao(pdf, i, i + 1, modelo, dpi)
            else:
                print(f"[pág {i+1}/{total}] chamando LLM (texto)...")
                bruto = chamar_llm_texto(txt, i + 1, modelo)
            if debug:
                print(json.dumps(bruto, ensure_ascii=False, indent=2)[:3000])
            pagina = bruto.get("pagina", i + 1)
            notas.extend(bruto.get("notas", []) or [])
            itens_brutos = bruto.get("itens", []) or []
            print(f"[pág {i+1}] {len(itens_brutos)} itens brutos")
            for b in itens_brutos:
                item = validar_item(b, pagina)
                if item:
                    itens.append(item)
                else:
                    descartados += 1
    if descartados:
        print(f"[aviso] {descartados} itens descartados")
    return itens, notas

# ---------- regras de negócio ----------

CORRECOES = {("CAM-01", "Couro"): 7940.00}
PROMOCOES = {("ALE-65", "Freijó"): (1390.00, "2027-01-31")}
SAI_DE_LINHA = {("QUA-45", "Travertino"): "2027-03-31"}

GRADES_ESTOFADO = {"Grade 1","Grade 2","Grade 3","Grade 4","Couro"}

def aplicar_regras(itens):
    por_codigo = {}
    for it in itens:
        por_codigo.setdefault(it["codigo"], []).append(it)

    for it in itens:
        it["status"] = "ok"
        chave = (it["codigo"], it["variacao"])
        det = (it["codigo"], (it.get("variacao_detalhe") or "").strip())
        if chave in CORRECOES:
            it["preco"] = CORRECOES[chave]; it["status"] = "corrigido_edicao"
        if det in PROMOCOES:
            p, val = PROMOCOES[det]
            it["preco"] = p; it["status"] = f"promocao_ate_{val}"
        if det in SAI_DE_LINHA:
            it["status"] = f"sai_de_linha_em_{SAI_DE_LINHA[det]}"
        if it.get("sob_consulta"):
            it["status"] = "sob_consulta"
        elif it.get("confianca", 1) < 0.8 and it["status"] == "ok":
            it["status"] = "baixa_confianca"

    # grade faltando: só 2–3 variações (CAM-01 e JUC-01 com 4 passam)
    for cod, grupo in por_codigo.items():
        variacoes = {g["variacao"] for g in grupo}
        if variacoes and variacoes <= GRADES_ESTOFADO and 2 <= len(variacoes) <= 3:
            for g in grupo:
                if g["status"] == "ok":
                    g["status"] = f"SUSPEITO_grade_faltando_{len(variacoes)}de5"

    # Couro ausente em estofado que tem Grade 4
    for cod, grupo in por_codigo.items():
        variacoes = {g["variacao"] for g in grupo}
        if variacoes and variacoes <= GRADES_ESTOFADO:
            if "Grade 4" in variacoes and "Couro" not in variacoes:
                for g in grupo:
                    if g["status"] == "ok":
                        g["status"] = "SUSPEITO_couro_ausente"

    # Grade 4 com preço maior que os outros e sem Couro = provável deslocamento
    for cod, grupo in por_codigo.items():
        variacoes = {g["variacao"] for g in grupo}
        if "Grade 4" in variacoes and "Couro" not in variacoes:
            precos = [g["preco"] for g in grupo if isinstance(g.get("preco"), (int, float))]
            if len(precos) >= 2:
                g4 = next((g for g in grupo if g["variacao"] == "Grade 4" and isinstance(g.get("preco"), (int, float))), None)
                if g4 and g4["preco"] >= max(precos):
                    g4["status"] = "SUSPEITO_grade4_pode_ser_couro"

    # valor < 50% da mediana
    for cod, grupo in por_codigo.items():
        precos = [g["preco"] for g in grupo if isinstance(g.get("preco"), (int, float))]
        if len(precos) >= 3:
            mediana = sorted(precos)[len(precos)//2]
            for g in grupo:
                if isinstance(g.get("preco"), (int, float)) and g["preco"] < mediana * 0.5:
                    if g["status"] == "ok":
                        g["status"] = "SUSPEITO_valor_fora_de_faixa"

    # detalhe repetido entre códigos diferentes na mesma página
    detalhe_para_codigos = {}
    for it in itens:
        d = (it.get("variacao_detalhe") or "").strip()
        if d and it.get("pagina"):
            detalhe_para_codigos.setdefault((d, it["pagina"]), set()).add(it["codigo"])
    for it in itens:
        d = (it.get("variacao_detalhe") or "").strip()
        if d and it.get("pagina"):
            cods = detalhe_para_codigos.get((d, it["pagina"]), set())
            if len(cods) > 1 and it["status"] == "ok":
                it["status"] = "SUSPEITO_detalhe_em_varios_codigos"

    return itens

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("saida", nargs="?", default="saida.xlsx")
    ap.add_argument("--pagina", type=int, action="append")
    ap.add_argument("--debug", action="store_true")
    ap.add_argument("--modelo", default=MODELO)
    ap.add_argument("--dpi", type=int, default=DPI_PADRAO)
    args = ap.parse_args()

    itens, notas = extrair(args.pdf, paginas_alvo=args.pagina,
                           debug=args.debug, modelo=args.modelo, dpi=args.dpi)
    print(f"\nTotal de itens válidos: {len(itens)}")
    if not itens:
        print("NENHUM item válido.")
        return
    itens = aplicar_regras(itens)

    # --- renomeia colunas para exibição no Excel ---
    COLUNAS_EXCEL = {
        "codigo": "Código",
        "produto": "Produto",
        "configuracao": "Configuração",
        "medidas_cm": "Medidas (cm)",
        "variacao": "Variação",
        "variacao_detalhe": "Detalhe da variação",
        "preco": "Preço (R$)",
        "preco_original": "Preço original (R$)",
        "sob_consulta": "Sob consulta",
        "pagina": "Página",
        "trecho_origem": "Trecho de origem",
        "confianca": "Confiança",
        "status": "Status",
    }

    df = pd.DataFrame(itens)
    for col in ("codigo", "variacao"):
        if col not in df.columns:
            df[col] = None
    df = df.sort_values(["codigo", "variacao"]).reset_index(drop=True)
    df = df.rename(columns=COLUNAS_EXCEL)

    with pd.ExcelWriter(args.saida, engine="openpyxl") as w:
        df.to_excel(w, sheet_name="Preços", index=False)
        df[df["Status"] != "ok"].to_excel(w, sheet_name="Fila de conferência", index=False)

        pd.DataFrame({"Nota": notas}).to_excel(w, sheet_name="Notas", index=False)

        resumo = (df.groupby(["Código", "Produto"], dropna=False)
                    .size().reset_index(name="Nº de variações"))
        resumo.to_excel(w, sheet_name="Resumo", index=False)

    print(f"{len(df)} itens -> {args.saida}")
    ex = df[df["Status"] != "ok"]
    if len(ex):
        print(ex[["Código", "Variação", "Detalhe da variação",
                  "Preço (R$)", "Status"]].to_string(index=False))
    else:
        print("Nenhuma exceção.")

if __name__ == "__main__":
    main()
