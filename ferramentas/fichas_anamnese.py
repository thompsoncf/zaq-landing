"""As fichas de anamnese da página /ficha-de-anamnese.html: o conteúdo, num lugar só, e os três formatos que saem dele
(a prévia na página, o PDF e o Word).

Uso (na raiz do repositório), sempre que mudar uma pergunta:
    python3 ferramentas/fichas_anamnese.py        # gera fichas/*.pdf e fichas/*.docx (Chrome, playwright, python-docx e pymupdf)
    python3 ferramentas/gerar_paginas_seo.py      # gera a página, com a mesma ficha

Regra do conteúdo: é modelo em branco, para o profissional revisar. Não dá diagnóstico, não promete segurança e não isenta
ninguém de responsabilidade. Nenhum dado de paciente passa pelo site.
"""

from __future__ import annotations

import html
import shutil
import subprocess
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
PASTA = RAIZ / "fichas"
ENDERECO = "zaq-ia.com/ficha-de-anamnese.html"

# Os tipos de linha de uma ficha:
#   ("campos", [(rótulo, peso), ...])       uma linha com um ou mais espaços para escrever
#   ("escrever", rótulo, n)                 o rótulo e n linhas em branco
#   ("sim_nao", pergunta, complemento)      ( ) Sim ( ) Não, e o que escrever se for sim ("" = nada)
#   ("marcar", rótulo, [opções])            caixinhas
#   ("lados", rótulo, [achados])            tabela com pé direito e pé esquerdo
#   ("tabela", rótulo, [(coluna, peso)], n) tabela em branco com n linhas
#   ("nota", texto)                         texto corrido
# A opção "Outra" ganha um espaço para escrever qual. A frente da folha é do paciente, que assina embaixo; o verso, do
# profissional: `verso` é o que começa na segunda página.
IDENTIFICACAO = ("Identificação", [
    ("campos", [("Nome", 3), ("Nascimento", 1.2)]),
    ("campos", [("Telefone", 1.3), ("CPF", 1.2), ("Profissão", 1.5)]),
    ("campos", [("Endereço", 3), ("Cidade", 1.2)]),
    ("campos", [("Em caso de emergência, avisar", 2.6), ("Telefone", 1.3)]),
])
DECLARACAO = ("Declaração", [
    ("nota", "As respostas são verdadeiras, e aviso o profissional se alguma coisa mudar. Sei que estes dados são usados no "
             "meu atendimento e guardados com sigilo."),
    ("campos", [("Data", 1), ("Assinatura do paciente ou responsável", 3)]),
])


def atendimentos(linhas: int):
    return ("tabela", "Próximos atendimentos", [("Data", 1), ("O que foi feito", 4.4), ("Assinatura", 1.6)], linhas)


QUEM_ATENDEU = ("campos", [("Profissional", 2), ("Registro no conselho", 1.9), ("Assinatura", 1.7)])

FICHAS = [
    {
        "id": "geral",
        "nome": "Consulta geral",
        "titulo": "Ficha de anamnese",
        "arquivo": "ficha-de-anamnese-geral",
        "para": "Consultório e clínica médica, fisioterapia, nutrição e outras áreas da saúde.",
        "secoes": [
            IDENTIFICACAO,
            ("Motivo da consulta", [
                ("escrever", "O que trouxe você hoje, com as suas palavras", 2),
                ("escrever", "Quando começou, o que melhora, o que piora e o que já tentou", 2),
            ]),
            ("Alergias e medicamentos", [
                ("sim_nao", "Tem alergia a remédio, alimento, látex ou outra coisa?", "Qual e o que acontece"),
                ("sim_nao", "Usa algum medicamento, vitamina ou suplemento?", "Nome, dose e horário"),
                ("escrever", "", 2),
            ]),
            ("Histórico de saúde", [
                ("marcar", "Marque o que tem ou já teve", [
                    "Pressão alta", "Diabetes", "Doença do coração", "AVC", "Asma ou bronquite", "Problema de tireoide",
                    "Doença dos rins", "Doença do fígado", "Trombose", "Problema de coagulação", "Convulsão ou epilepsia",
                    "Câncer", "Ansiedade ou depressão", "Outra"]),
                ("sim_nao", "Já fez cirurgia ou ficou internado?", "Qual e quando"),
                ("sim_nao", "Usa marca-passo, prótese ou implante?", "Qual"),
                ("sim_nao", "Está grávida, pode estar ou está amamentando?", ""),
                ("marcar", "Na família (pais, irmãos, avós)", [
                    "Pressão alta", "Diabetes", "Doença do coração", "AVC", "Câncer", "Trombose"]),
            ]),
            ("Hábitos", [
                ("sim_nao", "Fuma?", "Quanto por dia"),
                ("sim_nao", "Bebe álcool?", "Com que frequência"),
                ("sim_nao", "Faz atividade física?", "Qual e quantas vezes por semana"),
                ("campos", [("Horas de sono", 1), ("Água por dia", 1), ("Alimentação", 2)]),
            ]),
            DECLARACAO,
        ],
        "verso": [
            ("Para o profissional preencher", [
                ("campos", [("Pressão", 1), ("Frequência", 1), ("Temperatura", 1), ("Peso", 0.8), ("Altura", 0.8)]),
                ("escrever", "Exame físico", 6),
                ("escrever", "Avaliação e hipótese", 4),
                ("escrever", "Conduta, pedidos de exame e retorno", 4),
                QUEM_ATENDEU,
                atendimentos(7),
            ]),
        ],
    },
    {
        "id": "estetica",
        "nome": "Estética",
        "titulo": "Ficha de anamnese para estética",
        "arquivo": "ficha-de-anamnese-estetica",
        "para": "Estética facial e corporal, limpeza de pele, depilação, massagem e drenagem.",
        "secoes": [
            IDENTIFICACAO,
            ("O que a pessoa procura", [
                ("escrever", "O que incomoda, em que região e o que espera do tratamento", 2),
            ]),
            ("Saúde", [
                ("sim_nao", "Está grávida, pode estar ou está amamentando?", ""),
                ("sim_nao", "Tem alergia a cosmético, remédio, anestésico, látex ou iodo?", "Qual"),
                ("sim_nao", "Usa medicamento de uso contínuo ou anticoagulante?", "Qual"),
                ("sim_nao", "Usa ou usou isotretinoína no último ano?", "Quando parou"),
                ("sim_nao", "Usa marca-passo, prótese metálica ou implante?", "Onde"),
                ("sim_nao", "Tem queloide ou dificuldade para cicatrizar?", ""),
                ("marcar", "Marque o que tem ou já teve", [
                    "Diabetes", "Pressão alta", "Doença do coração", "Trombose ou varizes", "Epilepsia", "Doença autoimune",
                    "Câncer", "Problema de tireoide", "Herpes", "Ferida ou infecção na pele", "Outra"]),
            ]),
            ("Pele e procedimentos", [
                ("sim_nao", "Usa ácido ou retinoide em casa?", "Qual"),
                ("sim_nao", "Tomou sol ou fez bronzeamento nas últimas semanas?", ""),
                ("sim_nao", "Usa protetor solar todo dia?", ""),
                ("sim_nao", "Já fez peeling, laser, toxina, preenchimento ou fios?", "Qual, onde e quando"),
                ("sim_nao", "Já teve reação a algum procedimento?", "Qual"),
            ]),
            ("Hábitos", [
                ("campos", [("Água por dia", 1), ("Horas de sono", 1), ("Atividade física", 1.6)]),
                ("marcar", "", ["Fuma", "Bebe álcool", "Intestino preso", "Passa muito tempo em pé"]),
            ]),
            ("Fotos", [
                ("marcar", "", ["Autorizo só para o meu prontuário", "Autorizo também divulgar, sem o meu nome", "Não autorizo"]),
            ]),
            DECLARACAO,
        ],
        "verso": [
            ("Para o profissional preencher", [
                ("marcar", "Tipo de pele", ["Normal", "Seca", "Oleosa", "Mista", "Sensível"]),
                ("marcar", "Fototipo", ["I", "II", "III", "IV", "V", "VI"]),
                ("marcar", "Avaliação", [
                    "Acne", "Manchas", "Rosácea", "Linhas e rugas", "Flacidez", "Cicatriz", "Celulite", "Estrias",
                    "Gordura localizada"]),
                ("campos", [("Peso", 0.8), ("Altura", 0.8), ("Cintura", 0.9), ("Abdômen", 0.9), ("Quadril", 0.9), ("Coxa", 0.8)]),
                ("escrever", "O que observou, por região", 4),
                ("escrever", "Procedimento indicado, número de sessões e cuidados", 4),
                QUEM_ATENDEU,
                atendimentos(11),
            ]),
        ],
    },
    {
        "id": "podologia",
        "nome": "Podologia",
        "titulo": "Ficha de anamnese para podologia",
        "arquivo": "ficha-de-anamnese-podologia",
        "para": "Podólogo e clínica de podologia, com a avaliação de cada pé.",
        "secoes": [
            IDENTIFICACAO,
            ("Motivo do atendimento", [
                ("escrever", "O que incomoda, em qual pé e há quanto tempo", 2),
            ]),
            ("Saúde", [
                ("sim_nao", "Tem diabetes?", "Tipo, há quanto tempo e última glicemia"),
                ("sim_nao", "Sente formigamento, dormência ou falta de sensibilidade nos pés?", ""),
                ("sim_nao", "Já teve ferida no pé que demorou a fechar?", "Quando"),
                ("sim_nao", "Usa anticoagulante ou sangra com facilidade?", "Qual"),
                ("sim_nao", "Tem alergia a remédio, pomada, esmalte, látex ou anestésico?", "Qual"),
                ("sim_nao", "Usa outro medicamento de uso contínuo?", "Qual"),
                ("sim_nao", "Já fez cirurgia ou teve fratura nos pés ou nas pernas?", "Qual"),
                ("sim_nao", "Está grávida ou pode estar?", ""),
                ("marcar", "Marque o que tem ou já teve", [
                    "Pressão alta", "Doença do coração", "Má circulação", "Varizes", "Trombose", "Artrite ou artrose", "Gota",
                    "Psoríase", "Câncer", "Marca-passo", "Outra"]),
            ]),
            ("Rotina dos pés", [
                ("marcar", "Calçado que mais usa", ["Tênis", "Sapato fechado", "Salto", "Sandália ou chinelo", "Bota de segurança"]),
                ("campos", [("Número do calçado", 1), ("Tipo de meia", 1), ("Esporte", 1.4)]),
                ("marcar", "", ["Anda descalço em casa", "Passa muito tempo em pé", "Corta a unha arredondada",
                                "Tira a cutícula", "Usa palmilha"]),
            ]),
            DECLARACAO,
        ],
        "verso": [
            ("Para o profissional preencher", [
                ("lados", "O que encontrou em cada pé", [
                    "Unha encravada", "Micose de unha", "Micose de pele", "Calo", "Calosidade", "Fissura", "Verruga plantar",
                    "Ferida ou bolha", "Joanete ou outra deformidade", "Pulso presente", "Sensibilidade normal"]),
                ("nota", "Ferida, sinal de infecção, pulso fraco ou perda de sensibilidade, principalmente em quem tem "
                         "diabetes: encaminhe ao médico."),
                ("escrever", "Procedimento feito, produto usado e orientação", 4),
                QUEM_ATENDEU,
                atendimentos(11),
            ]),
        ],
    },
]


def e(t: str) -> str:
    return html.escape(t, quote=True)


# ---------------------------------------------------------------------------
# HTML: a mesma marcação serve a prévia da página e o PDF
# ---------------------------------------------------------------------------
def _linha_html(linha) -> str:
    tipo = linha[0]
    if tipo == "campos":
        return '<div class="f-campos">' + "".join(
            f'<span style="flex:{peso} 1 0"><i>{e(rotulo)}</i></span>' for rotulo, peso in linha[1]) + "</div>"
    if tipo == "escrever":
        rotulo = f"<p>{e(linha[1])}</p>" if linha[1] else ""
        return f'<div class="f-escrever">{rotulo}{"<hr>" * linha[2]}</div>'
    if tipo == "sim_nao":
        qual = f'<span class="f-qual"><i>{e(linha[2])}</i></span>' if linha[2] else ""
        return f'<div class="f-sn"><p>{e(linha[1])}</p><b>Sim</b><b>Não</b>{qual}</div>'
    if tipo == "marcar":
        rotulo = f"<p>{e(linha[1])}</p>" if linha[1] else ""
        outra = '<span class="f-qual"><i>Qual</i></span>' if linha[2][-1] == "Outra" else ""
        return f'<div class="f-marcar">{rotulo}<div>' + "".join(f"<b>{e(o)}</b>" for o in linha[2]) + f"{outra}</div></div>"
    if tipo == "tabela":
        total = sum(peso for _, peso in linha[2])
        cab = "".join(f'<th style="width:{100 * peso / total:.1f}%">{e(c)}</th>' for c, peso in linha[2])
        vazia = "<tr>" + "<td></td>" * len(linha[2]) + "</tr>"
        return f'<p class="f-rotulo">{e(linha[1])}</p><table class="f-tabela"><thead><tr>{cab}</tr></thead><tbody>{vazia * linha[3]}</tbody></table>'
    if tipo == "lados":
        corpo = "".join(f"<tr><td>{e(a)}</td><td><b></b></td><td><b></b></td></tr>" for a in linha[2])
        return (f'<table class="f-lados"><thead><tr><th>{e(linha[1])}</th><th>Direito</th><th>Esquerdo</th></tr></thead>'
                f"<tbody>{corpo}</tbody></table>")
    if tipo == "nota":
        return f'<p class="f-nota">{e(linha[1])}</p>'
    raise ValueError(tipo)


def ficha_html(f: dict, nivel: int = 3) -> str:
    """A ficha em branco. `nivel` é o do título dela na página (os blocos ficam um abaixo)."""
    def bloco(nome, linhas, classe=""):
        return f'<section{classe}><h{nivel + 1}>{e(nome)}</h{nivel + 1}>\n' + "\n".join(_linha_html(li) for li in linhas) + "</section>"

    blocos = [bloco(*b) for b in f["secoes"]]
    blocos += [bloco(*b, ' class="f-verso"' if i == 0 else "") for i, b in enumerate(f["verso"])]
    return f"""<div class="f-topo"><h{nivel}>{e(f["titulo"])}</h{nivel}><div class="f-campos"><span style="flex:2.4 1 0"><i>Clínica ou profissional</i></span><span style="flex:1 1 0"><i>Data</i></span></div></div>
{chr(10).join(blocos)}"""


# O papel: branco em qualquer tema, porque é a folha que sai da impressora
CSS_FICHA = """
.folha{--tinta:#16211B;--risco:#93A29A;--verde:#0B6B45;background:#fff;color:var(--tinta);font-family:var(--body,Arial,sans-serif);font-size:15px;line-height:1.35}
.folha h3{font-size:1.45em;line-height:1.15;color:var(--tinta);margin:0}
.folha h4{font-family:inherit;font-size:1em;font-weight:700;color:var(--verde);border-bottom:2px solid var(--verde);padding-bottom:3px;margin:0 0 9px}
.folha section{padding:0;margin-top:19px}
.folha p{margin:0}
.folha i{font-style:normal;color:#42534A;background:#fff;padding-right:6px}
.folha .f-campos{display:flex;flex-wrap:wrap;gap:4px 16px}
.folha .f-campos span,.folha .f-qual{display:flex;align-items:flex-end;min-width:118px;min-height:27px;border-bottom:1px solid var(--risco)}
.folha .f-escrever{margin-top:7px}
.folha .f-escrever hr{border:0;border-bottom:1px solid var(--risco);height:25px;margin:0}
.folha .f-sn{display:flex;flex-wrap:wrap;align-items:flex-end;gap:2px 14px;padding:4px 0}
.folha .f-sn p{flex:0 1 auto}
.folha .f-sn .f-qual{flex:1 1 170px;min-height:21px}
.folha b{font-weight:400;white-space:nowrap}
.folha b::before{content:"";display:inline-block;width:.82em;height:.82em;border:1.4px solid var(--tinta);border-radius:2px;margin-right:6px;vertical-align:-.09em}
.folha .f-marcar{margin:8px 0 4px}
.folha .f-marcar p{margin-bottom:4px}
.folha .f-marcar div{display:flex;flex-wrap:wrap;gap:5px 18px}
.folha .f-marcar b{white-space:normal}
.folha .f-lados{width:100%;border-collapse:collapse}
.folha .f-lados th,.folha .f-lados td{border-bottom:1px solid #D3DBD6;padding:4px 6px 4px 0;text-align:left;font-weight:400}
.folha .f-lados th{font-weight:600}
.folha .f-lados th+th,.folha .f-lados td+td{width:84px;text-align:center}
.folha .f-lados td b::before{margin:0}
.folha .f-marcar .f-qual{flex:1 1 70px;min-width:70px;min-height:0}
.folha .f-rotulo{margin-top:16px;font-weight:600}
.folha .f-tabela{width:100%;border-collapse:collapse;margin-top:6px}
.folha .f-tabela th,.folha .f-tabela td{border:1px solid var(--risco);padding:4px 7px;text-align:left;font-weight:400;color:#42534A}
.folha .f-tabela td{height:29px}
.folha .f-nota{background:#EEF5F1;border-radius:8px;padding:9px 12px;margin:9px 0}
"""

# No papel: o PDF e a página impressa pelo navegador usam as mesmas medidas
CSS_PAPEL = """
@page{size:A4;margin:11mm 14mm 13mm}
*{box-sizing:border-box}
body{margin:0;background:#fff;-webkit-print-color-adjust:exact;print-color-adjust:exact}
.folha{font-family:"Liberation Sans",Arial,sans-serif;font-size:10.6pt}
.folha section{margin-top:8px}
.folha h4{break-after:avoid;margin-bottom:5px}
.folha .f-verso{break-before:page;margin-top:0}
.folha .f-verso .f-escrever{margin-top:12px}
.folha .f-verso .f-escrever hr{height:25px}
.folha .f-verso .f-campos{margin-top:10px}
.folha .f-nota{padding:6px 10px;margin:5px 0}
.folha .f-tabela td{height:32px}
.folha .f-sn,.folha .f-marcar,.folha .f-campos,.folha .f-escrever,.folha .f-nota,.folha tr{break-inside:avoid}
.folha .f-campos span{min-width:0;min-height:23px}
.folha .f-escrever hr{height:21px}
.folha .f-sn{padding:2px 0;flex-wrap:nowrap}
.folha .f-marcar{margin:6px 0 3px}
.folha .f-marcar div{gap:4px 18px}
.folha .f-sn p{flex:0 0 auto}
.folha .f-sn .f-qual{min-width:0;flex:1 1 0;min-height:18px}
.folha .f-lados th,.folha .f-lados td{padding:2.5px 6px 2.5px 0}
"""


def _chrome() -> str:
    for nome in ("google-chrome", "chromium", "chromium-browser"):
        if shutil.which(nome):
            return nome
    raise SystemExit("precisa do Chrome para gerar o PDF")


def gerar_pdf(f: dict) -> Path:
    from playwright.sync_api import sync_playwright
    destino = PASTA / f"{f['arquivo']}.pdf"
    pagina = (f'<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>{e(f["titulo"])}</title>'
              f'<style>{CSS_FICHA}{CSS_PAPEL}</style></head><body><div class="folha">{ficha_html(f)}</div></body></html>')
    rodape = ('<div style="width:100%;font:7.5pt Arial;color:#5E6F66;padding:0 14mm;display:flex;justify-content:space-between">'
              f'<span>Modelo grátis do Zaq · {ENDERECO}</span>'
              '<span><span class="pageNumber"></span> de <span class="totalPages"></span></span></div>')
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=shutil.which(_chrome()))
        aba = nav.new_page()
        aba.set_content(pagina)
        aba.pdf(path=str(destino), format="A4", print_background=True, display_header_footer=True, header_template="<span></span>",
                footer_template=rodape, margin={"top": "11mm", "bottom": "13mm", "left": "14mm", "right": "14mm"})
        nav.close()
    import fitz                                     # frente e verso: a folha que passa disso perdeu o sentido
    if (n := len(fitz.open(destino))) != 2:
        raise SystemExit(f"{destino.name} saiu com {n} páginas; a ficha tem de caber em frente e verso")
    return destino


def gerar_docx(f: dict) -> Path:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_TAB_ALIGNMENT, WD_TAB_LEADER
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor

    util = 17.8                                     # largura escrita, em cm (A4 menos as margens)
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(1.6)
    sec.top_margin, sec.bottom_margin = Cm(1.4), Cm(1.5)
    base = doc.styles["Normal"]
    base.font.name, base.font.size = "Arial", Pt(10.5)
    base.element.rPr.rFonts.set(qn("w:eastAsia"), "Arial")
    base.paragraph_format.space_after = base.paragraph_format.space_before = Pt(0)
    for nome, tam, cor in (("Title", 17, "16211B"), ("Heading 1", 11.5, "0B6B45")):
        st = doc.styles[nome]
        st.font.name, st.font.size, st.font.bold, st.font.color.rgb = "Arial", Pt(tam), True, RGBColor.from_string(cor)
        rf = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
            rf.set(qn(a), "Arial")
        for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
            rf.attrib.pop(qn(a), None)
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(0 if nome == "Title" else 9), Pt(4)
    borda = doc.styles["Title"].element.pPr.find(qn("w:pBdr"))
    if borda is not None:
        doc.styles["Title"].element.pPr.remove(borda)

    def risco(p, ate: float):
        p.paragraph_format.tab_stops.add_tab_stop(Cm(ate), WD_TAB_ALIGNMENT.LEFT, WD_TAB_LEADER.LINES)

    def campos(lista):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        total, x = sum(peso for _, peso in lista), 0.0
        for i, (rotulo, peso) in enumerate(lista):
            x += util * peso / total
            p.add_run(("  " if i else "") + rotulo + ": ")
            risco(p, x)
            p.add_run("\t")

    def linha_vazia():
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        risco(p, util)
        p.add_run("\t")

    def tabela(cabecalho, larguras, linhas, altura=0.0):
        t = doc.add_table(rows=1, cols=len(cabecalho))
        t.style, t.alignment, t.autofit = "Table Grid", WD_TABLE_ALIGNMENT.LEFT, False
        for c, tx in zip(t.rows[0].cells, cabecalho):
            c.paragraphs[0].add_run(tx).bold = True
        for linha in linhas:
            nova = t.add_row()
            if altura:
                nova.height = Cm(altura)
            for c, tx in zip(nova.cells, linha):
                c.paragraphs[0].add_run(tx)
        for col, w in zip(t.columns, larguras):          # o LibreOffice lê a largura da coluna; o Word, a da célula
            col.width = Cm(w)
        recuo = OxmlElement("w:tblInd")                  # sem isto a borda da tabela sai da margem do texto
        recuo.set(qn("w:w"), "108")
        recuo.set(qn("w:type"), "dxa")
        t._tbl.tblPr.find(qn("w:tblLayout")).addprevious(recuo)     # a ordem dos campos é a que o Word exige
        for linha in t.rows:
            linha._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
            for c, w in zip(linha.cells, larguras):
                c.width = Cm(w)

    doc.add_paragraph(f["titulo"], style="Title")
    campos([("Clínica ou profissional", 2.4), ("Data", 1)])
    for i, (nome, linhas) in enumerate(f["secoes"] + f["verso"]):
        titulo = doc.add_paragraph(nome, style="Heading 1")
        if i == len(f["secoes"]):
            titulo.paragraph_format.page_break_before = True
        for li in linhas:
            if li[0] == "campos":
                campos(li[1])
            elif li[0] == "escrever":
                if li[1]:
                    p = doc.add_paragraph(li[1])
                    p.paragraph_format.space_before, p.paragraph_format.keep_with_next = Pt(4), True
                for _ in range(li[2]):
                    linha_vazia()
            elif li[0] == "sim_nao":
                p = doc.add_paragraph(f"{li[1]}  (  ) Sim  (  ) Não")
                p.paragraph_format.space_before = Pt(4)
                if li[2]:
                    p.add_run(f"  {li[2]}: ")
                    risco(p, util)
                    p.add_run("\t")
            elif li[0] == "marcar":
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(5)
                if li[1]:
                    p.add_run(li[1] + ": ")
                # o espaço de dentro dos parênteses e o do nome não quebram: a caixinha não se separa da palavra
                p.add_run("   ".join("(\u00a0\u00a0)\u00a0" + o.replace(" ", "\u00a0") for o in li[2]))
                if li[2][-1] == "Outra":
                    p.add_run(": ")
                    risco(p, util)
                    p.add_run("\t")
            elif li[0] == "lados":
                tabela((li[1], "Direito", "Esquerdo"), (util - 5.2, 2.5, 2.5), [(a, "(  )", "(  )") for a in li[2]])
            elif li[0] == "tabela":
                p = doc.add_paragraph()
                p.paragraph_format.space_before, p.paragraph_format.space_after, p.paragraph_format.keep_with_next = Pt(10), Pt(4), True
                p.add_run(li[1]).bold = True
                total = sum(peso for _, peso in li[2])
                tabela([c for c, _ in li[2]], [(util - 0.2) * peso / total for _, peso in li[2]], [[""] * len(li[2])] * li[3], altura=0.75)
            elif li[0] == "nota":
                p = doc.add_paragraph(li[1])
                p.paragraph_format.space_before = Pt(5)
    pe = sec.footer.paragraphs[0]
    r = pe.add_run(f"Modelo grátis do Zaq · {ENDERECO}")
    r.font.size, r.font.color.rgb = Pt(7.5), RGBColor.from_string("5E6F66")
    doc.settings.element.find(qn("w:zoom")).set(qn("w:percent"), "100")
    doc.core_properties.title, doc.core_properties.author = f["titulo"], "Zaq"
    destino = PASTA / f"{f['arquivo']}.docx"
    doc.save(destino)
    return destino


def main() -> None:
    PASTA.mkdir(exist_ok=True)
    for f in FICHAS:
        for arq in (gerar_pdf(f), gerar_docx(f)):
            print(arq.relative_to(RAIZ), f"{arq.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
