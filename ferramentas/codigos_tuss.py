"""A tabela 22 da TUSS (procedimentos e eventos em saúde) que a página /codigo-tuss.html consulta.

Quando a ANS publicar versão nova (site da ANS › Padrão TISS › Representação de Conceitos em Saúde, o .zip):
    python3 ferramentas/codigos_tuss.py "TUSS 22 - PROCEDIMENTOS ... .xlsx" 202701     # grava dados/tuss-22-202701.json
    (mude VERSAO aqui embaixo e apague o .json antigo)
    python3 ferramentas/gerar_paginas_seo.py
    python3 ferramentas/conferir_busca_tuss.py                                         # a busca ainda acha o que deve

O texto da ANS é CC BY-ND 3.0: o código e o nome saem como ela publica, com a fonte. O que é nosso é a busca: DIA_A_DIA
(a lista curta da página, que também vem primeiro no resultado) e SINONIMOS (a palavra que a clínica usa -> a que a ANS usa).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
VERSAO = "202611"
VERSAO_TXT = "novembro de 2026"
ARQUIVO = f"dados/tuss-22-{VERSAO}.json"

DIA_A_DIA = [
    ("Consultas", ["10101012", "10101039", "10101020", "10102019", "50000144", "50000560", "50001221", "50000586"]),
    ("Exames de laboratório", [
        "40304361", "40302040", "40302733", "40301605", "40301583", "40301591", "40302547", "40301630", "40302580",
        "40302504", "40302512", "40316521", "40316491", "40311210", "40310213", "40303110", "40316270", "40302830",
        "40316572", "40316149", "40305767", "40308391", "40304370", "40307760"]),
    ("Exames de imagem", [
        "40901122", "40901300", "40901238", "40901114", "40901203", "40808041", "40805026", "41001010", "41001079",
        "41101014", "41101316", "40808130"]),
    ("Coração e pulmão", ["40101010", "40901106", "40101037", "20102020", "20102038", "40105075"]),
    ("Outros exames e procedimentos", ["40201120", "40201082", "40601137", "41301102", "40103072", "30102022", "20104065"]),
    ("Terapias", ["50000470", "50000616", "50000080", "50000160", "31601014"]),
]

# (o que a pessoa escreve, sem acento e em minúscula; o que procurar). Vale na ordem: a frase antes da palavra solta.
# No que procurar, o espaço é "e", a barra é "ou", "=" é a palavra inteira (sem ele, basta começar igual) e "*" é a
# própria palavra escrita.
SINONIMOS = [
    ("colesterol total e fracoes|lipidograma", "perfil lipidico"),
    ("teste de gravidez|exame de gravidez|beta hcg|beta-hcg|betahcg", "hcg"),
    ("urina tipo 1|urina tipo i|urina 1|sumario de urina|eas|urina rotina", "rotina urina"),
    ("exame de fezes|epf", "parasitologico"),
    ("parto normal", "parto vaginal"),
    ("tipo sanguineo|tipagem sanguinea|tipagem", "grupo sanguineo"),
    ("glicemia em jejum|glicemia de jejum", "glicose"),
    ("raio x|raio-x|raios x|raiox|radiografia", "=rx|radiograf"),
    ("tomografia computadorizada|tomografia|tomo", "=tc|tomograf"),
    ("ressonancia magnetica|ressonancia", "=rm|ressonanc"),
    ("ultrassonografia|ultrassom|ultrasom|ultra som|usg|ecografia", "=us|ultrass"),
    ("eletrocardiograma|eletro", "=ecg|eletrocardio"),
    ("eletroencefalograma", "=eeg|eletroencef|eletrencef"),
    ("ecocardiograma|ecocardio|eco", "ecodoppler|ecocardio"),
    ("teste de esteira|esteira|teste de esforco", "ergometric"),
    ("papanicolau|papanicolaou|preventivo", "citopatolog cervico"),
    ("glicemia", "glicose|glicem"),
    ("hba1c|a1c", "glicada"),
    ("tgo|ast", "oxalacetica"),
    ("tgp|alt", "piruvica"),
    ("gama gt|ggt|gama-gt", "gama-glutamil"),
    ("ttpa", "tromboplastina"),
    ("tap", "protrombina"),
    ("pcr quantitativa|proteina c", "proteina reativa"),
    ("urocultura|cultura de urina", "cultura urina"),
    ("botox", "botulin"),
    ("cesarea", "cesarian"),
    ("catarata", "facectomia|catarata"),
    ("vesicula", "vesicula|colecist"),
    ("apendicite|apendice", "apendic"),
    ("amigdala|amigdalas", "amigdal"),
    ("fimose", "postectomia"),
    ("hernia", "hernia|herniorraf"),
    ("cera de ouvido|cera no ouvido|lavagem de ouvido|limpeza de ouvido", "cerumen"),
    ("fundo de olho", "fundoscopia|oftalmoscopia|retina"),
    ("pressao do olho|pressao ocular", "tonometria"),
    ("dentista", "odontolog"),
    ("tratamento de canal|canal do dente", "endodont"),
    ("extracao de dente|arrancar dente", "exodontia"),
    ("joelho|ombro|cotovelo|tornozelo|punho|quadril", "*|articulac"),
    ("lombar", "lombar|lombo"),
    ("pulmao", "pulmao|pulmon|torax"),
    ("cabeca|cerebro", "cranio|encefal|cerebr"),
    ("abdomen|abdominal|barriga", "abdom"),
    ("tireoide|tiroide", "tireoid|tireoest"),
    ("rim|rins", "rins|rena|=rim|urinario"),
    ("seio", "mama"),
]


def ler() -> dict[str, str]:
    return {linha[0]: linha[1] for linha in json.loads((RAIZ / ARQUIVO).read_text(encoding="utf-8"))}


def do_xlsx(caminho: str, versao: str) -> None:
    import openpyxl
    linhas = []
    for r in openpyxl.load_workbook(caminho, read_only=True).worksheets[1].iter_rows(values_only=True):
        if str(r[0] or "").strip().isdigit():
            linhas.append([str(r[0]), r[1]] + ([r[4].strftime("%Y-%m-%d")] if r[4] else []))
    if len(linhas) < 5000:
        raise SystemExit(f"só {len(linhas)} códigos: a planilha mudou de formato, confira antes de publicar")
    destino = RAIZ / f"dados/tuss-22-{versao}.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(linhas, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(destino.relative_to(RAIZ), len(linhas), "códigos")


if __name__ == "__main__":
    do_xlsx(sys.argv[1], sys.argv[2])
