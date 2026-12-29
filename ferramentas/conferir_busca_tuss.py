"""Abre /codigo-tuss.html no Chrome e confere se a busca acha o que a clínica procura. Rode depois de mudar a tabela, os
sinônimos ou o script:  python3 ferramentas/conferir_busca_tuss.py
"""

from __future__ import annotations

import functools
import http.server
import shutil
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parent.parent
# (o que a pessoa escreve, o código que tem de sair, até que posição)
CASOS = [
    ("consulta", "10101012", 1), ("Consulta médica em consultório", "10101012", 3), ("10101012", "10101012", 1),
    ("1.01.01.01-2", "10101012", 1), ("40304", "40304361", 1), ("hemograma", "40304361", 1), ("hemograma completo", "40304361", 1),
    ("papanicolau", "40601137", 1), ("Preventivo", "40601137", 1), ("glicemia", "40302040", 1), ("glicemia de jejum", "40302040", 1),
    ("hemoglobina glicada", "40302733", 1), ("tsh", "40316521", 1), ("TGO", "40302504", 1), ("tgp", "40302512", 1),
    ("urina tipo 1", "40311210", 1), ("EAS", "40311210", 1), ("urocultura", "40310213", 1), ("exame de fezes", "40303110", 1),
    ("teste de gravidez", "40305767", 2), ("beta hcg", "40305767", 2), ("vitamina d", "40302830", 1), ("PSA", "40316149", 1),
    ("colesterol total", "40301605", 1), ("proteína c reativa", "40308391", 2), ("vdrl", "40307760", 1), ("sífilis", "40307760", 3),
    ("ultrassom do abdome", "40901122", 1), ("ultrassom abdomen total", "40901122", 1), ("ultrassom transvaginal", "40901300", 1),
    ("ultrassom obstétrico", "40901238", 1), ("ultrassom da tireoide", "40901203", 1), ("ultrassom de mama", "40901114", 1),
    ("ultrassom de próstata", "40901750", 3), ("mamografia", "40808041", 1), ("raio x do tórax", "40805026", 1),
    ("raio-x torax", "40805026", 1), ("RX coluna lombar", "40802051", 3), ("tomografia de crânio", "41001010", 1),
    ("tomografia computadorizada do tórax", "41001079", 1), ("ressonância do joelho", "41101316", 1),
    ("ressonância magnética do crânio", "41101014", 1), ("densitometria óssea", "40808130", 1), ("eletrocardiograma", "40101010", 1),
    ("ecocardiograma", "40901106", 1), ("teste de esteira", "40101037", 1), ("holter", "20102020", 1), ("mapa", "20102038", 1),
    ("eletroencefalograma", "40103170", 4), ("endoscopia", "40201120", 1), ("colonoscopia", "40201082", 1), ("espirometria", "40105075", 2),
    ("audiometria", "40103072", 1), ("psicólogo", "50000470", 2), ("psicoterapia", "50000470", 2), ("sessão de fono", "50000616", 1),
    ("terapia ocupacional", "50000080", 1), ("fisioterapia", "50000144", 1), ("nutricionista", "50000560", 1), ("acupuntura", "31601014", 1),
    ("biópsia de pele", "30102022", 1), ("cera de ouvido", "20104065", 1), ("parto normal", "31309127", 1), ("cesárea", "31309054", 1),
    ("cirurgia de catarata", "30306027", 3), ("vasectomia", "31205046", 1), ("laqueadura", "31304010", 2), ("apendicite", "31003079", 1),
    ("vesícula", "31005497", 12), ("fimose", "31206220", 1), ("hérnia inguinal", "31009115", 2), ("tratamento de canal", "85200166", 6),
    ("dentista", "81000030", 4), ("limpeza de ouvido", "20104065", 1),
    ("cirurgia de varizes", "30907144", 6), ("cirurgia do joelho", "30726034", 200), ("teste do pezinho", "40312160", 3), ("cirurgia", "", 0),
]


class _Calado(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def main() -> None:
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Calado, directory=str(RAIZ)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    ruins = 0
    with sync_playwright() as p:
        nav = p.chromium.launch(executable_path=shutil.which("google-chrome") or shutil.which("chromium"))
        aba = nav.new_page()
        erros: list[str] = []
        aba.on("pageerror", lambda x: erros.append(str(x)))
        aba.goto(f"http://127.0.0.1:{srv.server_port}/codigo-tuss.html", wait_until="domcontentloaded")
        aba.focus("#q")
        for texto, codigo, ate in CASOS:
            aba.fill("#q", texto)
            aba.keyboard.press("Enter")
            aba.wait_for_function("!document.querySelector('#achados').textContent.includes('Abrindo a tabela')")
            aba.focus("#q")
            achou = aba.evaluate("[...document.querySelectorAll('#achados li')].map(l=>[l.children[0].textContent,l.children[1].textContent])")
            pos = next((i + 1 for i, (c, _) in enumerate(achou) if c == codigo), 0)
            if codigo and (not pos or pos > ate) or not achou:
                ruins += 1
                print(f"RUIM  {texto!r}: {codigo} na posição {pos or 'nenhuma'} (tinha de ser até {ate})")
                for c, t in achou[:5]:
                    print("        ", c, t[:90])
        nav.close()
    srv.shutdown()
    print(f"{len(CASOS) - ruins} de {len(CASOS)} buscas certas; erros na página: {erros or 'nenhum'}")
    raise SystemExit(1 if ruins or erros else 0)


if __name__ == "__main__":
    main()
