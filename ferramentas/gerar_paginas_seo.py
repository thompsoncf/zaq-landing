"""Gera as páginas de busca do site (uma por ramo, a de IA e a de Teresina),
o sitemap.xml e o llms.txt.

Fonte única dos recursos de cada ramo: os <article class="ramo"> do index.html.
Este script só acrescenta o texto de abertura e as perguntas de cada página;
o que o Zaq faz em cada ramo continua sendo escrito num lugar só, na home.

Uso (na raiz do repositório):
    python3 ferramentas/gerar_paginas_seo.py

Regra do conteúdo: nada aqui pode prometer o que a home não diz. Número só com
data (o da home é de 27/12/2026); nome de cliente, nunca.

A página de clínica é a do anúncio do Google e tem conteúdo próprio (CLINICA): o que
ela diz do sistema foi conferido no Guia do Zaq. Quem chega pelo anúncio fala com a IA
no número oficial; quem chega pelo site continua indo para o WHATS.
"""

from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import quote

import codigos_tuss
from fichas_anamnese import CSS_FICHA, CSS_PAPEL, FICHAS, ficha_html

RAIZ = Path(__file__).resolve().parent.parent
SITE = "https://zaq-ia.com"
WHATS = "5586981885930"
# O número oficial do Zaq, onde a IA responde primeiro. Só para quem vem do anúncio.
WHATS_ANUNCIO = "5586995255525"
# O código que o Zaq lê na mensagem e mostra na origem do lead: [#G1], ou com a letra do grupo de anúncio,
# que vem no utm_content do link: A clínica, B estética, C hospital, D construção, E ficha de anamnese, F código TUSS.
CODIGO_ANUNCIO = "G1"
# Os ramos com anúncio no Google e a mensagem pronta de quem chega por ele.
ANUNCIO_MSG = {
    "clinica": "Oi! Vi o Zaq no Google e quero uma demonstração para a minha clínica.",
    "hospital": "Oi! Vi o Zaq no Google e quero uma demonstração para o meu hospital.",
    "obras": "Oi! Vi o Zaq no Google e quero uma demonstração para a minha construtora.",
    "ficha": "Oi! Peguei a ficha de anamnese no site e quero uma demonstração do Zaq para a minha clínica.",
    "tuss": "Oi! Usei a busca de código TUSS no site e quero uma demonstração do Zaq para a minha clínica.",
}
ANUNCIO_AVISO = "Quem responde primeiro é a nossa IA. Depois, uma pessoa da equipe continua com você."
CSS_ANUNCIO = "\n.so-anuncio{color:var(--text-dim);font-size:.92rem;max-width:44ch;margin-top:12px}\n"
# A conversão "tocou no WhatsApp" do Google Ads, no formato "AW-000000000/rotulo". Vazia, nada do Google
# entra na página. Preenchida, a etiqueta só carrega para quem veio do anúncio.
CONVERSAO_GOOGLE = "AW-18574835646/NgEoCNCDp7gdEL7_lZlF"
HOJE = date.today().isoformat()

# ---------------------------------------------------------------------------
# Conteúdo próprio de cada página. Os recursos (lista e tela) vêm da home.
# ---------------------------------------------------------------------------
RAMOS = [
    {
        "id": "clinica",
        "slug": "sistema-para-clinica",
        "nome": "Clínica",
        "titulo": "Sistema para clínica com IA no WhatsApp | Zaq",
        "h1": "Sistema para clínica, com IA no WhatsApp",
        "descricao": "A IA atende no WhatsApp e marca a consulta. Agenda, prontuário, caixa e repasse no mesmo lugar, com uma equipe que treina a sua, ajusta o sistema e acompanha de perto.",
        "abertura": "A IA atende no WhatsApp e marca a consulta. Agenda, prontuário e caixa ficam no mesmo lugar. E a nossa equipe treina a sua, ajusta o sistema ao jeito da clínica e acompanha de perto.",
        "msg": "Oi! Tenho uma clínica e quero um orçamento do Zaq",
        "perguntas": [
            ("O paciente consegue marcar sozinho?", "Consegue. O link de agendamento mostra os horários livres; o paciente confirma, remarca ou cancela sozinho, e o lembrete sai no WhatsApp."),
            ("O Zaq tem prontuário?", "Tem: prontuário com evolução assinada, fotos e documentos, ao lado da fila de atendimento do profissional."),
            ("A IA vai falar com o paciente no lugar da recepção?", "Só como você quiser: fora do horário da recepção ou o tempo todo. Quando alguém da equipe responde, a IA para naquela conversa."),
            ("Quem vê os dados dos pacientes?", "Cada pessoa da equipe entra com o próprio acesso e vê só o que o perfil dela permite."),
            ("Serve para a minha especialidade?", "Agenda, WhatsApp, caixa e repasse servem para qualquer uma. O prontuário tem modelo para dermatologia, cardiologia, ortopedia, ginecologia, pediatria, oftalmologia, psicologia, fisioterapia dermatofuncional e outras, além do texto livre."),
        ],
    },
    {
        "id": "policlinica",
        "slug": "sistema-para-policlinica",
        "nome": "Policlínica",
        "titulo": "Sistema para policlínica e clínica multidisciplinar com IA | Zaq",
        "h1": "Sistema para policlínica, com todas as especialidades juntas",
        "descricao": "Para policlínica e clínica multidisciplinar: agenda de todas as especialidades, uma ou mais unidades, guias e sessões do convênio, prontuário, caixa, repasse e IA no WhatsApp.",
        "abertura": "Vários profissionais, vários planos e às vezes mais de uma unidade. O Zaq junta a agenda, as guias do convênio, o prontuário, o caixa e o WhatsApp, e a nossa equipe treina a sua e acompanha de perto.",
        "msg": "Oi! Tenho uma policlínica e quero um orçamento do Zaq",
        "perguntas": [
            ("Funciona com mais de uma unidade?", "Funciona. As unidades ficam na mesma conta, cada uma pode ter o seu número de WhatsApp, e os números aparecem separados por unidade."),
            ("Controla as sessões que o convênio autorizou?", "Controla: mostra quantas sessões restam na guia, avisa a guia repetida e aponta o que falta antes de mandar o lote ao plano."),
            ("Cada especialidade tem o seu prontuário?", "Tem modelo para cardiologia, ortopedia, ginecologia, pediatria, psicologia, fonoaudiologia e outras, além do texto livre."),
            ("Quem vê os dados dos pacientes?", "Cada pessoa da equipe entra com o próprio acesso e vê só o que o perfil dela permite."),
        ],
    },
    {
        "id": "hospital",
        "slug": "sistema-para-hospital",
        "nome": "Hospital",
        "titulo": "Sistema para hospital: leitos, centro cirúrgico e recepção | Zaq",
        "h1": "Sistema para hospital, da recepção à alta",
        "descricao": "Para hospital-dia, centro de diagnóstico, maternidade e pronto atendimento: quadro de leitos, centro cirúrgico, farmácia por posto, conta do atendimento, laudos, prontuário e IA no WhatsApp.",
        "abertura": "A recepção, a enfermagem, o centro cirúrgico e o caixa trabalham no mesmo sistema. O Zaq mostra quem está em cada leito, organiza a cirurgia e soma a conta do paciente até a alta.",
        "msg": "Oi! Falo por um hospital e quero um orçamento do Zaq",
        "perguntas": [
            ("Separa consulta, exame e cirurgia?", "Separa. Consultas, exames, testes, cirurgias e procedimentos ficam no catálogo e nos relatórios, cada grupo com o seu número."),
            ("Como fica o paciente que faltou?", "O funil do hospital tem a etapa “faltou e não remarcou” e a mensagem de voltar a chamar."),
            ("Como fecha a conta do paciente internado?", "As diárias, o que a enfermagem lançou e a cirurgia entram na conta do atendimento. Na alta, o que há para receber vai para a fila do caixa."),
            ("Organiza o centro cirúrgico?", "Organiza: o mapa mostra cada sala por horário, e o orçamento da cirurgia pode ser por pacote ou por locação de sala."),
            ("O laudo sai pelo Zaq?", "Sai. O técnico prepara o texto, o médico confere e conclui, com assinatura digital ou impresso para assinar, e a recepção acompanha a entrega."),
        ],
    },
    {
        "id": "eventos",
        "slug": "sistema-para-buffet-e-eventos",
        "nome": "Eventos e festas",
        "titulo": "Sistema para buffet e espaço de festas com IA no WhatsApp | Zaq",
        "h1": "Sistema para buffet e eventos, do primeiro oi ao pós-festa",
        "descricao": "Para buffet infantil e adulto, espaço de festas, cerimonial e decoração: a data e os convidados lidos na conversa do WhatsApp, aviso de data ocupada, proposta por link, contrato e sinal via Pix.",
        "abertura": "Buffet, espaço de festas, cerimonial e decoração: o Zaq lê a data, o tipo e os convidados na própria conversa do WhatsApp, avisa quando duas festas caem no mesmo dia e leva o lead da visita ao contrato com sinal via Pix.",
        "msg": "Oi! Trabalho com eventos e quero um orçamento do Zaq",
        "perguntas": [
            ("O sistema avisa data ocupada?", "Avisa. O card lê a data na conversa e avisa quando duas festas caem no mesmo dia."),
            ("Como ficam o contrato e o sinal?", "Proposta por link e contrato que fecha o negócio e abre o financeiro; o sinal via Pix tem baixa sozinha."),
        ],
    },
    {
        "id": "estandes",
        "slug": "sistema-para-venda-de-stands",
        "nome": "Stand de vendas",
        "titulo": "Sistema para venda de stands em feiras, com mapa e IA | Zaq",
        "h1": "Sistema para venda de stands, do mapa ao stand quitado",
        "descricao": "Para feira, outlet, bazar e evento com stands: mapa público com pré-reserva, funil do lojista que anda sozinho, contrato por empresa, sinal via Pix e custo por stand vendido.",
        "abertura": "Feira, outlet, bazar e evento com stands para lojista: mapa público da edição com pré-reserva, funil do lojista que anda sozinho e o custo de cada stand vendido a partir do anúncio.",
        "msg": "Oi! Vendo stands em feira e quero um orçamento do Zaq",
        "perguntas": [
            ("O lojista escolhe o stand sozinho?", "Escolhe. No mapa público da edição o lojista escolhe o stand e faz a pré-reserva com vencimento; a gestão bloqueia o que não vende."),
            ("Dá para saber quanto custou cada stand vendido?", "Dá. Quem clica no anúncio e reserva pelo mapa cai no card certo, e você vê o custo por stand vendido."),
        ],
    },
    {
        "id": "led",
        "slug": "sistema-para-loja-de-iluminacao",
        "nome": "Iluminação e LED",
        "titulo": "Sistema para loja de iluminação e LED com IA | Zaq",
        "h1": "Sistema para loja de iluminação e LED, do balcão à obra",
        "descricao": "Para loja de iluminação, distribuidora de material elétrico e LED e projetos luminotécnicos: catálogo com ficha técnica, orçamento com aceite no celular, estoque por endereço, expedição e acompanhamento da obra.",
        "abertura": "Loja de iluminação, distribuidor de LED e projetos luminotécnicos: catálogo com ficha técnica, orçamento com aceite no celular, estoque por endereço, expedição e a sala do projeto para acompanhar a obra do cliente.",
        "msg": "Oi! Tenho uma loja de iluminação e LED e quero um orçamento do Zaq",
        "perguntas": [
            ("Dá para importar o catálogo?", "Dá: o catálogo entra pela planilha, com ficha técnica, marcas, NCM conferido e preço por lista de cliente."),
            ("O cliente aprova o orçamento pelo celular?", "Aprova. O orçamento tem aceite no celular, alçada de aprovação e desconto, e toda proposta vira card no funil da loja."),
        ],
    },
    {
        "id": "otica",
        "slug": "sistema-para-otica",
        "nome": "Ótica",
        "titulo": "Sistema de gestão para ótica, com WhatsApp e IA | Zaq",
        "h1": "Sistema para ótica: receita, laboratório e entrega num lugar só",
        "descricao": "Para ótica de rua e rede com várias lojas: ordem de serviço com a receita, aviso de óculos prontos no WhatsApp, central que distribui o cliente e boletim de cada loja.",
        "abertura": "Ótica de rua ou rede com central e várias lojas: ordem de serviço com o grau da receita, mensagens que saem sozinhas quando os óculos ficam prontos e um boletim de cada loja.",
        "msg": "Oi! Tenho uma ótica e quero um orçamento do Zaq",
        "perguntas": [
            ("Avisa o cliente quando os óculos ficam prontos?", "Avisa sozinho, e também lembra quem não buscou, a receita que faz um ano e a lente de contato acabando."),
            ("Funciona para rede com várias lojas?", "Funciona: a central leva o cliente para a loja certa, o vendedor da loja atende e o supervisor é avisado."),
        ],
    },
    {
        "id": "suplementos",
        "slug": "sistema-para-loja-de-suplementos",
        "nome": "Suplementos e cozinha fit",
        "titulo": "Sistema para loja de suplementos e marmitaria fit | Zaq",
        "h1": "Sistema para loja de suplementos e cozinha fit",
        "descricao": "Para loja de suplementos, marmitaria fit, confeitaria e padaria: custo de cada prato pela ficha técnica, curva ABC, venda no balcão e pelo WhatsApp com entrega, caixa e estoque.",
        "abertura": "Loja de suplementos, marmitaria fit, confeitaria e padaria: a prateleira e a cozinha na mesma conta, com o custo de cada prato, curva ABC e venda no balcão e pelo WhatsApp.",
        "msg": "Oi! Tenho uma loja de suplementos e quero um orçamento do Zaq",
        "perguntas": [
            ("Calcula o custo de cada marmita?", "Calcula pela ficha técnica; a produção do dia baixa os insumos, sobe o prato pronto e imprime a etiqueta."),
            ("Vende pelo WhatsApp com entrega?", "Vende: no balcão e pelo WhatsApp, com entrega, saindo do lugar certo do estoque."),
        ],
    },
    {
        "id": "hortifruti",
        "slug": "sistema-para-hortifruti",
        "nome": "Hortifrúti e CEASA",
        "titulo": "Sistema para hortifrúti, cestas e compra no CEASA | Zaq",
        "h1": "Sistema para hortifrúti, do pedido da semana ao CEASA",
        "descricao": "Para fornecedor de cestas, sacolão e distribuidor que compra no CEASA: pedidos pelo WhatsApp, compra somada dos pedidos, romaneio da rota e financeiro da semana sem planilha.",
        "abertura": "Fornecedor de cestas, sacolão e distribuidor que compra no CEASA: pedidos da semana pelo WhatsApp, compra somada dos pedidos, romaneio da rota para o motorista e o financeiro da semana sem planilha.",
        "msg": "Oi! Trabalho com hortifrúti e quero um orçamento do Zaq",
        "perguntas": [
            ("Ele soma o que comprar no CEASA?", "Soma: a compra sai dos pedidos, dizendo quanto de cada item comprar na quarta para entregar na quinta."),
            ("O motorista recebe a rota?", "Recebe o romaneio da rota; a nota do fornecedor é conferida e o estoque fica com o que chegou de verdade."),
        ],
    },
    {
        "id": "prefeitura",
        "slug": "sistema-para-fornecedor-de-prefeitura",
        "nome": "Venda para prefeitura",
        "para": "quem vende para prefeitura",
        "titulo": "Sistema para fornecedor de prefeitura: contratos e atas | Zaq",
        "h1": "Sistema para quem vende para prefeitura",
        "descricao": "Para distribuidora e fornecedor de órgão público: saldo do contrato e da ata item por item, pedidos por secretaria, compras, estoque, entregas, notas e o que falta receber.",
        "abertura": "O contrato foi assinado, e agora vêm os pedidos de cada secretaria. O Zaq controla o saldo de cada item, a separação, a entrega, a nota e o que cada prefeitura ainda deve.",
        "msg": "Oi! Vendo para prefeitura e quero um orçamento do Zaq",
        "perguntas": [
            ("O Zaq procura ou disputa licitação por mim?", "Não. Ele começa quando o contrato ou a ata está assinado, e cuida do saldo, dos pedidos, das entregas, das notas e do que falta receber."),
            ("Preciso digitar o contrato inteiro?", "Não. O Zaq lê o PDF do contrato, da ata ou do aditivo e monta os itens, os preços e a vigência. Você confere antes de gravar."),
            ("E se a prefeitura pedir mais do que o saldo?", "O pedido é conferido com o saldo de cada item. O que passa do contrato aparece na conferência, antes de separar a mercadoria."),
            ("A nota do meu sistema fiscal entra no saldo?", "Entra pelo XML, uma ou várias de uma vez. Você confere e o saldo do contrato é atualizado."),
        ],
    },
    {
        "id": "obras",
        "slug": "sistema-para-construtora",
        "nome": "Construção e reforma",
        "titulo": "Sistema para construtora: orçamento, diário de obra e medição | Zaq",
        "h1": "Sistema para construtora, do projeto à medição",
        "descricao": "Para construtora, reforma, loteamento e engenharia: orçamento a partir das pranchas, cronograma, teto de gastos por etapa, diário de obra pelo celular, medição com fotos e material contado.",
        "abertura": "O Zaq lê as pranchas do projeto e ajuda a montar o orçamento. Depois acompanha a obra: cronograma, gasto de cada etapa, diário pelo celular e a medição do mês, com as fotos, para o cliente.",
        "msg": "Oi! Trabalho com construção e quero um orçamento do Zaq",
        "perguntas": [
            ("O mestre de obras precisa de senha?", "Não. O app do mestre entra pelo WhatsApp: foto da etapa, etapa feita e material usado, sem nenhum valor na tela dele."),
            ("Controla o material da obra?", "Controla: a nota vira material contado, a baixa é registrada por casa e o almoxarifado avisa o mínimo."),
            ("Tem diário de obra?", "Tem. O engenheiro registra o andamento pelo app, com foto, e fecha o diário do dia. O que o coordenador aprova entra na medição do mês."),
            ("O orçamento sai sozinho do projeto?", "Não sozinho. O Zaq lê as pranchas em PDF e levanta o que está escrito nelas; você confere, mede o que falta e decide os preços."),
        ],
    },
    {
        "id": "seguros",
        "slug": "sistema-para-corretora-de-seguros",
        "nome": "Corretora de seguros",
        "titulo": "CRM e sistema para corretora de seguros, com IA | Zaq",
        "h1": "Sistema para corretora de seguros que avisa a renovação",
        "descricao": "Para corretora de auto, frota, vida, residencial, empresarial e saúde: aviso de renovação 60, 30 e 15 dias antes, funil de cotação, comissão a receber da seguradora e IA no primeiro contato.",
        "abertura": "Auto, frota, vida, residencial, empresarial e saúde: carteira de apólices que avisa o corretor antes do fim da vigência, funil de cotação e um financeiro que entende que a comissão vem da seguradora.",
        "msg": "Oi! Tenho uma corretora de seguros e quero um orçamento do Zaq",
        "perguntas": [
            ("Avisa a renovação das apólices?", "Avisa no celular do corretor 60, 30 e 15 dias antes do fim da vigência, com prêmio, comissão estimada e classe de bônus."),
            ("A IA atende o lead do anúncio?", "Atende: o lead chega no WhatsApp ligado ao anúncio, a IA faz o primeiro contato e passa para o corretor."),
        ],
    },
    {
        "id": "servicos",
        "slug": "sistema-para-empresa-de-servicos",
        "nome": "Serviços e consultoria",
        "titulo": "CRM com IA para consultoria, agência e empresa de serviços | Zaq",
        "h1": "CRM com IA para empresa de serviços e consultoria",
        "descricao": "Para consultoria, agência, contabilidade, advocacia, software e educação: lead PJ com segmento e porte, reunião na agenda, proposta aprovada por link e contrato assinado pelo celular.",
        "abertura": "Consultoria, agência, contabilidade, advocacia, software e educação: lead PJ com segmento e porte, reunião na agenda, proposta aprovada por link e contrato de prestação de serviços assinado pelo celular.",
        "msg": "Oi! Tenho uma empresa de serviços e quero um orçamento do Zaq",
        "perguntas": [
            ("O cliente aprova a proposta por link?", "Aprova: a proposta tem cara de documento, cada serviço com o que inclui, e o cliente aprova pelo link."),
            ("Tem contrato assinado pelo celular?", "Tem. O contrato de prestação de serviços é assinado pelo celular, e a venda só conta com o contrato assinado."),
        ],
    },
]

# O acompanhamento de perto, em toda página: (ajusta o Zaq a quem, o que a gente entende, quem aprende, para a sua o quê).
PERTO = {
    "": ("à sua empresa", "Entende como vocês vendem, atendem e cobram, e deixa as telas, as etapas e as regras do seu jeito.", "Cada pessoa aprende a parte dela, com a empresa funcionando.", "empresa"),
    "clinica": ("à clínica", "Entende como vocês atendem, cobram e pagam os profissionais, e deixa a agenda, as telas e as regras do seu jeito.", "Recepção, profissionais e gestão aprendem cada um a sua parte, com a clínica funcionando.", "clínica"),
    "policlinica": ("à policlínica", "Entende as especialidades, os planos e as unidades, e deixa a agenda, as guias e os repasses do seu jeito.", "Recepção, faturamento, profissionais e gestão aprendem cada um a sua parte, com a policlínica funcionando.", "policlínica"),
    "hospital": ("ao hospital", "Entende o caminho do paciente, da recepção à alta, e deixa os leitos, as salas, os preços e as regras do seu jeito.", "Recepção, enfermagem, médicos e gestão aprendem cada um a sua parte, com o hospital funcionando.", "hospital"),
    "eventos": ("ao seu espaço", "Entende os seus pacotes, as visitas e o contrato, e deixa o funil, a agenda e a proposta do seu jeito.", "Quem vende, quem recebe a visita e quem cuida do dinheiro aprendem cada um a sua parte.", "empresa"),
    "estandes": ("à sua feira", "Entende os tamanhos, os preços e as regras de reserva, e deixa o mapa, o funil e o contrato do seu jeito.", "Vendedores e gestão aprendem cada um a sua parte, antes de a edição abrir.", "feira"),
    "led": ("à sua loja", "Entende como vocês orçam, dão desconto e entregam, e deixa o catálogo, as listas de preço e o estoque do seu jeito.", "Balcão, vendas, estoque e gestão aprendem cada um a sua parte, com a loja funcionando.", "loja"),
    "otica": ("à sua ótica", "Entende como vocês vendem, mandam para o laboratório e entregam, e deixa a ordem de serviço e os avisos do seu jeito.", "Atendimento, vendedores e gestão aprendem cada um a sua parte, com a loja funcionando.", "ótica"),
    "suplementos": ("à sua loja", "Entende o que você revende e o que sai da cozinha, e deixa os produtos, as fichas técnicas e o caixa do seu jeito.", "Balcão, cozinha e gestão aprendem cada um a sua parte, com a loja funcionando.", "loja"),
    "hortifruti": ("à sua semana", "Entende os dias de pedido, de compra e de entrega, e deixa os produtos, as cestas e as rotas do seu jeito.", "Quem vende, quem compra e quem entrega aprendem cada um a sua parte.", "empresa"),
    "prefeitura": ("à sua distribuidora", "Entende os contratos, as secretarias e o caminho do pedido, e deixa a aprovação, o estoque e o faturamento do seu jeito.", "Comercial, compras, depósito e financeiro aprendem cada um a sua parte, com os pedidos andando.", "distribuidora"),
    "obras": ("à sua construtora", "Entende como vocês orçam, compram e medem, e deixa as etapas, os tetos e os relatórios do seu jeito.", "Escritório, engenheiro, mestre e almoxarifado aprendem cada um a sua parte, com a obra andando.", "construtora"),
    "seguros": ("à sua corretora", "Entende os seus ramos, as seguradoras e as comissões, e deixa o funil, os avisos e o financeiro do seu jeito.", "Corretores e gestão aprendem cada um a sua parte, com a carteira rodando.", "corretora"),
    "servicos": ("à sua empresa", "Entende os seus serviços, a proposta e o contrato, e deixa o funil, a agenda e a cobrança do seu jeito.", "Quem vende, quem entrega e quem cobra aprendem cada um a sua parte.", "empresa"),
}

CONTATOS = "Contatos dos clientes, por planilha"
CONTRATO = "O texto do contrato da sua empresa"
FINANCEIRO = "O financeiro antigo: ele fica no sistema de hoje, e o caixa começa novo no Zaq"
# (o que costuma vir, o que não vem). Só o que o Zaq já importa hoje; conferido em 27/12/2026.
TROCA = {
    "clinica": (["Cadastro dos pacientes e convênios", "Prontuário, com as fotos", "Agenda e histórico de atendimentos", "Receitas, atestados e outros documentos"], [FINANCEIRO]),
    "policlinica": (["Cadastro dos pacientes e convênios", "Profissionais e procedimentos", "Agenda e histórico de atendimentos"], [FINANCEIRO]),
    "hospital": (["Cadastro dos pacientes e convênios", "O número da ficha que o paciente já tem", "Agenda e histórico de atendimentos"], [FINANCEIRO]),
    "eventos": ([CONTATOS, CONTRATO], [FINANCEIRO]),
    "estandes": (["Contatos dos lojistas, por planilha", CONTRATO], [FINANCEIRO]),
    "led": (["Catálogo, com marca, código e foto", "Estoque, com o endereço de cada produto", "Cadastro dos clientes"], ["Pedidos e orçamentos em aberto: eles terminam no sistema de hoje", FINANCEIRO]),
    "otica": ([CONTATOS], [FINANCEIRO]),
    "suplementos": (["Produtos, preços e estoque, por planilha"], [FINANCEIRO]),
    "hortifruti": (["Produtos, preços e estoque, por planilha"], [FINANCEIRO]),
    "prefeitura": (["Contratos, atas e aditivos, lidos do PDF", "Produtos e estoque, por planilha", "Notas já emitidas, pelo XML"], [FINANCEIRO]),
    "obras": (["As planilhas dos seus orçamentos antigos", "Projetos e documentos da obra", CONTATOS], [FINANCEIRO]),
    "seguros": (["Apólices em PDF, lidas pelo Zaq para você conferir", CONTATOS], [FINANCEIRO]),
    "servicos": ([CONTATOS, CONTRATO], [FINANCEIRO]),
}

# Só da página de clínica. Cada frase sobre o sistema foi conferida no Guia do Zaq em 27/12/2026.
CLINICA = {
    "conversa": [  # (quem fala, texto, hora)
        ("paciente", "Oi, boa noite! Ainda dá pra marcar consulta com a dermatologista?", "22:04"),
        ("zaq", "Boa noite, Luana! Dá sim. A Dra. Helena Prado tem quinta, às 9h ou às 14h30. Qual fica melhor?", "22:04"),
        ("paciente", "Quinta às 9h", "22:05"),
        ("zaq", "Prontinho! Consulta marcada, quinta, às 9h. Na véspera eu te lembro por aqui.", "22:06"),
    ],
    "rotina": [  # (imagem, largura, altura, o que a tela mostra, título, texto)
        ("clinica-vaga.webp", 760, 709, "Tela Vagas liberadas: um horário que abriu e os pacientes que cabem nele", "Cancelou? O Zaq chama outro paciente", "Ele mostra quem cabe no horário, a recepção aprova e o convite sai no WhatsApp. A vaga fica com quem responder primeiro."),
        ("clinica-prontuario.webp", 760, 766, "Tela do prontuário com o rascunho escrito pela IA para o profissional revisar", "A IA escreve o rascunho do prontuário", "Com o OK do paciente, ela escuta a consulta e escreve. O profissional revisa, corrige e assina. O áudio não fica guardado."),
        ("clinica-pacotes.webp", 760, 723, "Tela Pacotes: as sessões usadas de cada paciente e o botão de marcar a próxima", "Ninguém some no meio do pacote", "Cada atendimento finalizado desconta uma sessão, e uma tela mostra quem já pode marcar a próxima."),
        ("clinica-repasse.webp", 760, 685, "Tela Repasse do mês: quanto cada profissional tem a receber", "O repasse se calcula sozinho", "Você define a regra de cada procedimento uma vez. Cada profissional vê só o dele, e no fim do mês você gera a conta a pagar num toque."),
    ],
    "fecho": ("Veja o Zaq com a rotina da sua clínica.", "Mande uma mensagem no WhatsApp. A gente mostra o Zaq pela internet, e o orçamento vai por escrito."),
}

# As telas do sistema em cada página de ramo (27/12/2026): todas fotografadas no Zaq de verdade, com empresa e pessoas
# inventadas. A primeira tela do ramo continua vindo da home; estas são as outras. (imagem, o que aparece, título, texto)
TELA_TAM = (1200, 746)
TELAS = {
    "clinica": [
        ("tela-clinica-agenda.webp", "Agenda da clínica no Zaq: uma coluna por profissional, com quem confirmou e quem chegou", "A agenda de todos, lado a lado", "Uma coluna por profissional, com quem confirmou, quem chegou e o que falta receber."),
    ],
    "policlinica": [
        ("tela-policlinica-hoje.webp", "Tela Hoje da policlínica no Zaq: chegando, na espera, em atendimento e saindo", "A recepção vê o dia ao vivo", "Quem está chegando, quem espera e há quanto tempo, quem está em atendimento e quem vai sair."),
        ("tela-policlinica-caixa.webp", "Caixa da recepção no Zaq: pacientes a receber hoje e a venda aberta", "Ninguém sai sem passar no caixa", "O que cada paciente tem a pagar já aparece na lista. É escolher, receber e pronto."),
        ("tela-policlinica-pacientes.webp", "Lista de pacientes da policlínica no Zaq, com o próximo horário e a situação de cada ficha", "A ficha de cada paciente, à mão", "Último atendimento, próximo horário e o que falta completar, com a conversa a um toque."),
    ],
    "hospital": [
        ("tela-hospital-cirurgia.webp", "Mapa do centro cirúrgico no Zaq: três salas, com as cirurgias e a limpeza do dia", "O mapa do centro cirúrgico", "Cada sala com as cirurgias do dia, a hora de cada uma e a limpeza entre uma e outra."),
        ("tela-hospital-farmacia.webp", "Farmácia do hospital no Zaq: o que tem na farmácia, no posto e o que vence primeiro", "A farmácia e os postos no mesmo lugar", "Quanto tem em cada posto, o que repor hoje e o que vence primeiro."),
    ],
    "eventos": [
        ("tela-eventos-agenda.webp", "Agenda do salão de festas no Zaq: o mês com as festas marcadas e os sábados livres de cada mês", "Os sábados livres, mês a mês", "A agenda mostra as festas marcadas e conta quantos sábados ainda dá para vender."),
        ("tela-eventos-propostas.webp", "Propostas do salão no Zaq: data da festa, convidados, valor e o próximo passo de cada uma", "Cada proposta com o próximo passo", "Data da festa, convidados, valor e sinal. E o botão do que falta fazer."),
        ("tela-eventos-financeiro.webp", "Financeiro do salão no Zaq: o que entrou, o que saiu e quanto sobrou no mês", "O que entrou e o que sobrou", "Sinal, parcela e saldo de cada festa entram no mês certo, e a sobra aparece na hora."),
    ],
    "estandes": [
        ("tela-estandes-propostas.webp", "Propostas da feira no Zaq: cada lojista com o valor do stand e o próximo passo", "Cada lojista com o próximo passo", "Proposta enviada, sinal recebido, o que falta mandar. Nada depende da memória de alguém."),
        ("tela-estandes-financeiro.webp", "Financeiro da feira no Zaq: sinais e parcelas dos stands e quanto sobrou no mês", "Sinais e parcelas no lugar", "O que cada lojista pagou e quanto a feira já deixou no mês."),
    ],
    "led": [
        ("tela-led-orcamentos.webp", "Orçamentos da loja de iluminação no Zaq: valor em aberto, vendedor e situação de cada um", "Os orçamentos que estão na rua", "Quanto está em aberto, quem está sem resposta e o que vence em dois dias."),
        ("tela-led-funil.webp", "Funil da loja de iluminação no Zaq: do contato novo à visita técnica", "Do contato à visita técnica", "Quem chegou, quem pediu orçamento e em que pé está, com o vendedor de cada cliente."),
        ("tela-led-produtos.webp", "Cadastro de produtos da loja de iluminação no Zaq, com preço, saldo e o que está abaixo do mínimo", "Produto com preço e saldo", "Busca por descrição ou código, e o que está abaixo do mínimo salta aos olhos."),
    ],
    "otica": [
        ("tela-otica-funil.webp", "Funil da ótica no Zaq: receita recebida, orçamento enviado, no laboratório e pronto para retirar", "Da receita ao óculos pronto", "Cada cliente na sua etapa: receita recebida, orçamento, laboratório e pronto para retirar."),
        ("tela-otica-financeiro.webp", "Financeiro da ótica no Zaq: o sinal e o saldo de cada ordem de serviço", "O sinal e o saldo de cada OS", "O dinheiro da ordem de serviço entra sozinho no financeiro, com o nome do cliente."),
    ],
    "suplementos": [
        ("tela-suplementos-caixa.webp", "Caixa da loja de suplementos no Zaq: vendido no dia e os produtos que mais saem", "Venda no balcão em poucos toques", "Os produtos que mais saem viram botão, e o estoque baixa sozinho."),
        ("tela-suplementos-produtos.webp", "Produtos da loja de suplementos no Zaq, com saldo, preço e margem", "Saldo, preço e margem", "Quanto tem, quanto rende e o que já está abaixo do mínimo."),
    ],
    "hortifruti": [
        ("tela-hortifruti-embalagem.webp", "Embalagem das cestas do hortifrúti no Zaq: cliente, endereço e botão de embalado", "Uma cesta de cada vez", "O nome, o endereço e os itens de cada cesta, com a etiqueta e o botão de embalado."),
        ("tela-hortifruti-caixa.webp", "Caixa do hortifrúti no Zaq: vendido no dia e os produtos que mais saem", "O balcão no mesmo sistema", "Quem compra na hora passa pelo caixa, e o saldo de cada produto se acerta."),
    ],
    "prefeitura": [
        ("tela-prefeitura-painel.webp", "Contratos com prefeituras no Zaq: saldo a faturar, a receber e o que vence", "Todos os contratos numa tela", "Quanto falta faturar, quanto falta receber e qual contrato está para vencer."),
        ("tela-prefeitura-pedidos.webp", "Pedidos das prefeituras no Zaq: em conferência, em entrega e entregue sem nota", "O pedido, do papel à entrega", "Cada pedido com a sua etapa, e o aviso do que foi entregue e ainda não virou nota."),
        ("tela-prefeitura-faturamento.webp", "Faturamento dos contratos no Zaq: entregue sem nota e a receber por prefeitura", "O que falta faturar", "Entregue sem nota, a receber e há quanto tempo, por prefeitura e por contrato."),
        ("tela-prefeitura-entregas.webp", "Entregas às prefeituras no Zaq: montar a carga e o que está na rota", "A carga montada por rota", "Os pedidos prontos, a rota, o motorista e o que ainda está na rua."),
    ],
    "obras": [
        ("tela-obras-casa.webp", "Ficha de uma casa em obra no Zaq: gasto, venda e margem previstas e os papéis pendentes", "Quanto a casa custou até hoje", "Gasto contra o previsto, margem, custo por metro e os papéis que travam o repasse."),
        ("tela-obras-funil.webp", "Pré-venda da construtora no Zaq: quem pediu obra, quem ficou para depois e o valor de cada um", "Quem quer construir com você", "Cada pessoa que chamou, com a última mensagem, o valor e quem da equipe está cuidando."),
    ],
    "seguros": [
        ("tela-seguros-funil.webp", "Funil da corretora no Zaq: contatado, cotação enviada e proposta", "Da conversa à cotação", "Quem pediu, quem já recebeu a cotação e quem está esperando resposta."),
        ("tela-seguros-carteira.webp", "Carteira de apólices no Zaq: segurado, seguradora, ramo, fim da vigência e prêmio", "A carteira inteira numa lista", "Segurado, seguradora, fim da vigência e prêmio, com busca por nome, placa ou número."),
    ],
    "servicos": [
        ("tela-servicos-funil.webp", "Funil da empresa de serviços no Zaq: contatado, reunião marcada e proposta", "Do primeiro contato à proposta", "Cada empresa na sua etapa, com o valor e a última mensagem."),
        ("tela-servicos-agenda.webp", "Agenda da empresa de serviços no Zaq: o mês com as reuniões e os próximos compromissos", "As reuniões do mês", "O que tem hoje e nos próximos dias, com quem e a que horas."),
        ("tela-servicos-financeiro.webp", "Financeiro da empresa de serviços no Zaq: o que entrou, o que saiu e quanto sobrou no mês", "Quanto sobrou no mês", "As mensalidades que entraram, o que saiu e a sobra, sem planilha."),
    ],
}

# O app de quem vende: só para os ramos que têm vendedor e funil (as telas falam de lead, proposta e comissão).
APP_RAMOS = ("eventos", "estandes", "led", "seguros", "servicos")
APP_TELAS = [
    ("vendedor-fila.webp", "App do vendedor no Zaq: a lista de leads e de quem é a vez de responder", "O vendedor vê de quem é a vez"),
    ("vendedor-lead.webp", "App do vendedor no Zaq: a conversa com o cliente aberta no celular", "Responde o cliente do celular"),
    ("gestor-visao.webp", "App do gestor no Zaq: fechado na semana, leads novos e o funil do time", "O gestor acompanha a equipe"),
    ("agenda-cockpit.webp", "Agenda no app do Zaq: os compromissos de hoje e dos próximos dias", "A agenda do dia no bolso"),
]

# O que a IA faz, com as palavras da home (seções "A máquina de vendas").
IA_ITENS = [
    ("Atende o primeiro contato", "A IA atende no seu WhatsApp, entende o que a pessoa quer, qualifica, marca a visita ou a reunião conferindo a agenda e passa para o vendedor certo. Fora do horário, ela responde."),
    ("Resgata o lead que esfriou", "O Resgate da IA volta a chamar quem parou de responder, com três toques e um supervisor acompanhando."),
    ("Ajuda quem atende", "Ao lado de cada conversa, resposta sugerida, resumo e próximo passo."),
    ("Move o funil sozinha", "O card lê a conversa e anda sozinho quando o cliente responde ao preço."),
    ("Aprende com as dúvidas", "O que ela não soube responder aparece numa lista, com a resposta sugerida. Você aceita ou corrige, e ela passa a usar."),
    ("Liga a venda ao anúncio", "Cada lead chega ligado ao anúncio que o trouxe, cada anúncio recebe nota pelo que aconteceu depois do clique, e o Zaq devolve para a Meta quem comprou de verdade."),
    ("Faz o vídeo do lançamento", "No Studio, a peça e o vídeo vertical para Reels com IA, publicados no Instagram e no Facebook. A Marca diz o que a IA pode e não pode falar da sua empresa."),
]

PERGUNTAS_GERAIS = [
    ("Vocês treinam a minha equipe?", "Treinamos. A nossa equipe ajusta o Zaq, ensina cada pessoa a parte dela e continua acompanhando depois. E se faltar alguma coisa para a sua empresa, a gente avalia e constrói."),
    ("Quanto custa o Zaq?", "Não existe plano de prateleira. Você conta o que precisa pelo WhatsApp e recebe um valor para o seu caso, com o que entra e o que fica de fora, por escrito, no modelo de setup mais mensalidade."),
    ("Preciso estar em Teresina para usar?", "Não. O Zaq é feito em Teresina (PI), mas funciona pela internet, no painel e no WhatsApp, para empresa de qualquer cidade."),
]

PAGINA_IA = {
    "slug": "ia-no-whatsapp-para-empresas",
    "titulo": "Agente de IA para WhatsApp: atende, qualifica e marca | Zaq",
    "h1": "Agente de IA para WhatsApp que atende, qualifica e marca",
    "descricao": "Agente de IA para WhatsApp com CRM junto: atende o primeiro contato, tira dúvidas, qualifica, marca na agenda e passa para o vendedor. Para empresas de todo o Brasil, com equipe que acompanha de perto.",
    "abertura": "O agente de IA do Zaq atende no WhatsApp da sua empresa, com as palavras do seu ramo. Ele entende o que a pessoa quer, marca na agenda e entrega o cliente pronto para o vendedor, com tudo registrado no CRM.",
    "perguntas": [
        ("O que é um agente de IA para WhatsApp?", "É uma inteligência artificial que conversa com o cliente no WhatsApp da empresa. Ela entende o que a pessoa escreveu, responde com as informações da sua empresa e faz a próxima tarefa, como marcar um horário ou chamar o vendedor."),
        ("Qual é a diferença para um chatbot comum?", "O chatbot de menu pede para digitar 1, 2 ou 3. O agente do Zaq lê a mensagem do jeito que a pessoa escreve, consulta a agenda e a base da sua empresa e passa para uma pessoa quando não sabe."),
        ("O Zaq também é um CRM com WhatsApp?", "É. A conversa, o cartão do cliente no funil, a agenda, a proposta e o financeiro ficam no mesmo sistema."),
        ("A IA substitui o atendente?", "Não. Ela faz o primeiro contato, qualifica e passa para o vendedor certo; quem atende ganha resposta sugerida, resumo e próximo passo ao lado de cada conversa."),
        ("A IA responde fora do horário?", "Responde, e o lead que esfriou volta pelo Resgate da IA, com três toques e um supervisor acompanhando."),
        ("Quem ensina a IA sobre a minha empresa?", "A nossa equipe monta a base com você, e depois ela aprende com as dúvidas que aparecem. Quem decide o que ela pode dizer é a sua empresa."),
    ],
}

PAGINA_TERESINA = {
    "slug": "ia-para-empresas-em-teresina",
    "titulo": "IA para empresas em Teresina (PI): WhatsApp, vendas e gestão | Zaq",
    "h1": "IA para empresas em Teresina, feita em Teresina",
    "descricao": "O Zaq é um sistema com IA no WhatsApp feito em Teresina, Piauí: atendimento, funil de vendas, agenda e financeiro com as palavras do seu ramo. Clínica, hospital, ótica, buffet, construção, seguros e mais, com equipe que acompanha de perto.",
    "abertura": "O Zaq nasceu em Teresina, no Piauí, para o comércio e os serviços que vivem do WhatsApp. A IA atende o primeiro contato da sua empresa, e o painel junta atendimento, vendas, agenda e financeiro com as palavras do seu ramo.",
    "perguntas": [
        ("O Zaq atende empresas fora de Teresina?", "Atende. O Zaq funciona pela internet, no painel e no WhatsApp, para empresa de qualquer cidade."),
        ("Tem gente de verdade do outro lado?", "Tem. A conversa para montar o Zaq acontece no WhatsApp mesmo, com gente de verdade, e a equipe entra por link, sem senha."),
    ],
}


# ---------------------------------------------------------------------------
# Leitura da home
# ---------------------------------------------------------------------------
# A página da ficha: entrega o modelo pronto e, no fim, apresenta o Zaq. As perguntas e os arquivos da ficha moram em
# fichas_anamnese.py. Prazo de guarda: Lei 13.787/2018, art. 6º; dado de saúde: Lei 13.709/2018, art. 5º, II (conferidas
# em 29/12/2026). O que se diz do Zaq foi conferido no sistema no mesmo dia: a pré-consulta que o paciente
# responde pelo link (clinica_preconsulta: motivo, alergia, remédio e gravidez, NÃO a ficha inteira), a escuta que escreve
# só o que foi dito na consulta (clinica_escuta_rascunho) e o retorno que abre com a última consulta (clinica_modelos_evo).
PAGINA_FICHA = {
    "slug": "ficha-de-anamnese",
    "titulo": "Ficha de anamnese pronta: modelo grátis em Word e PDF | Zaq",
    "h1": "Ficha de anamnese pronta para imprimir",
    "descricao": "Baixe grátis a ficha de anamnese para consulta geral, estética e podologia. Em Word ou PDF, frente e verso, sem cadastro.",
    "abertura": "Em PDF, ou em Word para você mudar. A frente é do paciente e o verso, do profissional. Escolha o modelo:",
    "usar": [
        ("A frente é do paciente.", "Ele responde na recepção e assina embaixo. Confira as respostas junto com ele no começo do atendimento."),
        ("O verso é do profissional.", "Avaliação, conduta e os próximos atendimentos ficam na mesma folha."),
        ("Pergunte de novo a cada retorno.", "Alergia, remédio e gravidez mudam. Anote a mudança com a data."),
        ("Mude o que precisar.", "O arquivo do Word é seu: ponha a sua logo e troque as perguntas. É um modelo de apoio, e quem decide o que perguntar é o profissional responsável."),
    ],
    "comparacao": [  # (momento, no papel, no Zaq)
        ("Antes da consulta", "O paciente preenche tudo na recepção, com a prancheta na mão.", "Ele responde pelo celular, antes de sair de casa: o motivo da consulta, alergia, remédio e gravidez."),
        ("Durante a consulta", "O profissional divide a atenção entre o paciente e a caneta.", "Com o OK do paciente, a IA escuta a conversa e preenche os campos. O profissional revisa, corrige e assina."),
        ("Alergia", "Fica escrita dentro da pasta.", "Aparece como alerta na agenda e no alto do prontuário."),
        ("No retorno", "Alguém procura a pasta e lê tudo de novo.", "A consulta já abre com os diagnósticos e os remédios da última vez, para confirmar."),
        ("Depois", "A recepção liga para marcar a volta.", "A IA atende no WhatsApp e marca. A agenda, o caixa e o repasse ficam no mesmo lugar."),
    ],
    "perguntas": [
        ("O que é a ficha de anamnese?", "É a entrevista que abre o atendimento, por escrito: o que a pessoa sente, as doenças que já teve, as alergias, os remédios que usa e os hábitos. É por ela que o profissional sabe o que pode e o que não pode fazer naquele caso."),
        ("É grátis mesmo?", "É. Você baixa em PDF ou em Word, sem cadastro, e imprime quantas quiser."),
        ("Preciso digitar os dados do paciente aqui?", "Não. A ficha sai em branco e é preenchida no papel. Nenhum dado de paciente passa por este site."),
        ("Por quanto tempo devo guardar a ficha preenchida?", "Quando ela faz parte do prontuário do paciente, a Lei 13.787/2018 manda guardar por pelo menos 20 anos depois do último registro. Fora desse caso, confira a regra do seu conselho ou da vigilância sanitária da sua cidade."),
        ("Quem pode ver a ficha?", "Só quem cuida do atendimento. Para a LGPD, informação de saúde é dado sensível: guarde em lugar fechado, com acesso controlado."),
    ],
    "fecho": ("Quer sair do papel?", "Mande uma mensagem no WhatsApp. A gente mostra o Zaq funcionando com a rotina da sua clínica, e o orçamento vai por escrito."),
}


# A busca do código TUSS. A tabela e as palavras que a busca entende moram em codigos_tuss.py. O que se diz do convênio foi
# conferido no sistema em 29/12/2026 (Guia, clinica_tiss_guias, _lotes e _glosas). A lista da ANS NÃO vem dentro do Zaq: a
# clínica põe o código em cada procedimento, uma vez. E quem sobe o lote no portal do plano é a clínica.
PAGINA_TUSS = {
    "slug": "codigo-tuss",
    "titulo": "Código TUSS: busca na tabela TUSS atualizada da ANS | Zaq",
    "h1": "Ache o código TUSS pelo nome",
    "descricao": "Busca grátis na tabela TUSS atualizada da ANS: escreva papanicolau, ultrassom ou hemograma e copie o código. Quase 6 mil consultas, exames, cirurgias e terapias.",
    "abertura": "Escreva do seu jeito: papanicolau, raio x do tórax, ressonância do joelho. A busca encontra o nome que a ANS usa, e você copia o código.",
    "exemplos": ["papanicolau", "ressonância do joelho", "hemograma", "ultrassom transvaginal"],
    "comparacao": [
        ("O código", "Procurar toda vez que chega uma guia.", "Você põe uma vez em cada procedimento, e ele sai sozinho nas guias."),
        ("O preço de cada plano", "Uma tabela diferente para cada convênio.", "Cada plano com o seu preço. A recepção vê o código e o valor para conferir com a guia antes de atender."),
        ("As sessões autorizadas", "Contar no papel quantas ainda restam.", "A agenda mostra em que sessão o paciente está e avisa a hora de renovar a guia."),
        ("O fim do mês", "Juntar guia por guia e digitar no portal do plano.", "O Zaq aponta a guia incompleta e monta o arquivo do lote. Você só envia no portal."),
        ("A glosa", "Descobrir tarde que o plano não pagou.", "Você marca o que o plano recusou e o motivo, e o valor fica a receber enquanto corre o recurso."),
    ],
    "perguntas": [
        ("O que é o código TUSS?", "É o número de oito dígitos que identifica cada consulta, exame, cirurgia ou terapia nos planos de saúde. A lista é da ANS, a agência que regula os planos, e é a mesma para todos eles."),
        ("Se tem código, o plano é obrigado a cobrir?", "Não por causa do código. Ele só diz qual é o procedimento. O que o plano tem de cobrir está no Rol da ANS e no contrato do paciente."),
        ("Qual é a diferença entre TUSS e TISS?", "TUSS é a lista de códigos. TISS é o padrão das guias e dos arquivos que a clínica troca com o plano, e o código TUSS vai dentro deles."),
        ("Sou paciente. Preciso saber o código?", "Não. A clínica ou o laboratório é que põe o código na guia, a partir do pedido do seu médico."),
        ("Esta tabela está atualizada?", f"A busca usa a versão de {codigos_tuss.VERSAO_TXT}, a mais nova que a ANS tinha publicado em 29/12/2026. Antes de faturar, confira também a regra do plano: alguns usam códigos próprios."),
        ("E o código de material, remédio, diária e taxa?", "Fica em outras tabelas da ANS. Aqui estão os procedimentos, que são a tabela 22."),
    ],
    "fecho": ("Atende convênio?", "Mande uma mensagem no WhatsApp. A gente mostra o Zaq fazendo a guia, o lote e a conferência do que o plano pagou, e o orçamento vai por escrito."),
}


def ler_ramos_da_home() -> dict[str, dict]:
    texto = (RAIZ / "index.html").read_text(encoding="utf-8")
    achados = {}
    for m in re.finditer(r'<article class="ramo" id="ramo-(\w+)".*?</article>', texto, re.S):
        bloco = m.group(0)
        quem = re.search(r'<div class="quem">(.*?)</div>', bloco, re.S)
        frase = re.search(r'<p class="frase">(.*?)</p>', bloco, re.S)
        lista = re.search(r"<ul>(.*?)</ul>", bloco, re.S)
        img = re.search(r'<img src="([^"]+)" alt="([^"]*)" width="(\d+)" height="(\d+)"', bloco)
        if not (quem and frase and lista and img):
            raise SystemExit(f"ramo {m.group(1)}: a home mudou de formato; ajuste o gerador")
        itens = re.findall(r"<li>(.*?)</li>", lista.group(1), re.S)
        achados[m.group(1)] = {
            "quem": quem.group(1).strip(),
            "frase": frase.group(1).strip(),
            "itens": [i.strip() for i in itens],
            "img": img.group(1),
            "img_alt": img.group(2),
            "img_tam": (img.group(3), img.group(4)),
        }
    return achados


def ler_conversas_da_home() -> dict[str, str]:
    """A conversa de WhatsApp que a home mostra em cada ramo, sem a animação: o mesmo texto, para não ter duas versões."""
    texto = (RAIZ / "index.html").read_text(encoding="utf-8")
    achadas = {}
    for m in re.finditer(r'<div class="chat" data-chat="(\w+)">(.*?)\n        </div>', texto, re.S):
        falas = re.sub(r' (?:data-step|style="[^"]*")', "", m.group(2))
        achadas[m.group(1)] = "\n".join(linha.strip() for linha in falas.strip().splitlines())
    faltam = [r["id"] for r in RAMOS if r["id"] not in achadas]
    if faltam:
        raise SystemExit(f"a home não tem a conversa de {faltam}; ajuste o gerador")
    return achadas


def ler_numeros_da_home() -> tuple[list[tuple[str, str]], str]:
    texto = (RAIZ / "index.html").read_text(encoding="utf-8")
    sec = re.search(r'<section class="numeros".*?</section>', texto, re.S)
    if not sec:
        raise SystemExit("a home não tem mais a seção de números; ajuste o gerador")
    nums = re.findall(r'<div class="v">(.*?)</div><div class="l">(.*?)</div>', sec.group(0), re.S)
    nota = re.search(r'<p class="num-nota">(.*?)</p>', sec.group(0), re.S)
    return nums, (nota.group(1).strip() if nota else "")


# ---------------------------------------------------------------------------
# Montagem
# ---------------------------------------------------------------------------
def e(t: str) -> str:
    return html.escape(t, quote=True)


def sem_tags(t: str) -> str:
    # "125<small>mil</small>" vira "125 mil", não "125mil".
    t = re.sub(r"<small>", " ", t)
    return re.sub(r"<[^>]+>", "", t).strip()


def link_whats(msg: str, numero: str = WHATS) -> str:
    return f"https://wa.me/{numero}?text={quote(msg)}"


CSS = """
:root{--bg:#0A0F0C;--surface:#121A16;--line:#1E2A23;--neon:#25D366;--neon-bright:#46F58A;--neon-borda:#1E4A3A;--neon-fundo:#10241A;
--text:#EAF2ED;--text-dim:#8FA197;--text-faint:#5E6F66;--display:"Bricolage Grotesque",system-ui,sans-serif;--body:"Inter",system-ui,sans-serif;--mono:"JetBrains Mono",ui-monospace,monospace}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--text);font-family:var(--body);line-height:1.55;-webkit-font-smoothing:antialiased;overflow-x:hidden}
a{color:inherit}
.wrap{width:100%;max-width:820px;margin:0 auto;padding:0 20px}
.glow{position:fixed;top:-30%;left:50%;transform:translateX(-50%);width:140%;height:70vh;pointer-events:none;z-index:0;background:radial-gradient(ellipse at center,rgba(37,211,102,.14),transparent 60%);filter:blur(20px)}
nav{position:sticky;top:0;z-index:50;backdrop-filter:blur(12px);background:rgba(10,15,12,.78);border-bottom:1px solid var(--line)}
.nav-in{display:flex;align-items:center;justify-content:space-between;height:62px;gap:10px}
.logo{display:flex;align-items:center;gap:10px;font-family:var(--display);font-weight:800;font-size:22px;letter-spacing:-.02em;text-decoration:none}
.logo .mark{width:32px;height:32px;border-radius:9px;background:linear-gradient(145deg,var(--neon),#0FA85A);color:#04150C;display:grid;place-items:center;font-weight:800;font-size:19px}
.nav-cta{font-size:14px;font-weight:700;padding:9px 16px;border-radius:999px;background:var(--neon);color:#04150C;text-decoration:none;white-space:nowrap}
.nav-cta:hover{background:var(--neon-bright)}
.trilha{font-size:13px;color:var(--text-faint);margin-top:26px}
.trilha a{color:var(--text-dim)}
header,main,footer{position:relative;z-index:1}
header{padding:14px 0 6px}
.eyebrow{font-family:var(--mono);font-size:12px;letter-spacing:.16em;text-transform:uppercase;color:var(--neon);margin-top:18px}
h1{font-family:var(--display);font-weight:800;font-size:clamp(2rem,7vw,3rem);line-height:1.04;letter-spacing:-.03em;margin-top:10px;text-wrap:balance}
.sub{font-size:1.08rem;color:var(--text-dim);margin-top:16px;max-width:60ch}
.cta{display:inline-flex;align-items:center;gap:8px;margin-top:22px;font-weight:700;padding:13px 22px;border-radius:999px;background:var(--neon);color:#04150C;text-decoration:none}
.cta:hover{background:var(--neon-bright)}
section{padding:34px 0 6px}
h2{font-family:var(--display);font-weight:800;font-size:clamp(1.4rem,4.5vw,1.9rem);letter-spacing:-.02em;line-height:1.15}
h3{font-family:var(--display);font-weight:700;font-size:1.08rem;margin-top:16px}
p{margin-top:10px}
.dim{color:var(--text-dim)}
ul.lista{list-style:none;margin-top:14px;display:grid;gap:12px}
ul.lista li{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:14px 16px;color:var(--text-dim)}
ul.lista li b{color:var(--text)}
figure{margin-top:18px}
figure img{width:100%;height:auto;border-radius:14px;border:1px solid var(--line);display:block}
figcaption{font-size:13px;color:var(--text-faint);margin-top:8px}
.ia{display:grid;gap:12px;margin-top:14px}
@media(min-width:680px){.ia{grid-template-columns:1fr 1fr}}
.ia div{border:1px solid var(--neon-borda);background:var(--neon-fundo);border-radius:14px;padding:14px 16px}
.ia div:last-child:nth-child(odd){grid-column:1/-1}
.ia h3{margin-top:0}
.ia p{color:var(--text-dim);font-size:.95rem;margin-top:6px}
.nums{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px;margin-top:14px}
.nums div{background:var(--surface);border:1px solid var(--line);border-radius:14px;padding:12px 14px}
.nums b{font-family:var(--display);font-size:1.6rem;display:block}
.nums span{font-size:.86rem;color:var(--text-dim)}
.nota{font-size:12px;color:var(--text-faint);margin-top:8px}
details{border-bottom:1px solid var(--line);padding:14px 0}
summary{cursor:pointer;font-weight:600;list-style-position:outside}
details p{color:var(--text-dim)}
.ramos{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}
.ramos a{font-size:.9rem;padding:8px 14px;border-radius:999px;border:1px solid var(--line);color:var(--text-dim);text-decoration:none}
.ramos a:hover{border-color:var(--neon);color:var(--text)}
.fases{list-style:none;display:grid;margin-top:20px}
.fases li{border-top:1px solid var(--neon-borda);padding:18px 0}
.fases .quando{color:var(--neon);font-size:.92rem;font-weight:600;margin:0}
.fases h3{font-size:1.2rem;margin-top:5px}
.fases .dim{margin-top:7px}
.troca{display:grid;gap:26px;margin-top:8px}
.troca h3{padding-bottom:10px;border-bottom:2px solid var(--neon)}
.troca div+div h3{border-color:var(--text-faint)}
.troca ul{list-style:none}
.troca li{padding:11px 0;border-bottom:1px solid var(--line);color:var(--text-dim)}
@media(min-width:760px){
.fases{grid-template-columns:repeat(3,1fr);gap:30px}
.troca{grid-template-columns:1.25fr .75fr;gap:48px}
}
.fecha{margin:40px 0 50px;border:1px solid var(--neon-borda);background:var(--neon-fundo);border-radius:18px;padding:24px}
footer{border-top:1px solid var(--line);padding:30px 0;text-align:center}
footer p{color:var(--text-faint);font-size:13px;margin-top:6px}
footer a{color:var(--text-dim)}
a:focus-visible,summary:focus-visible{outline:2px solid var(--neon);outline-offset:3px}
"""

# Só das páginas de ramo: as telas em miniatura, a conversa do WhatsApp e o app da equipe.
CSS_RAMO = """
.minis{display:grid;gap:26px;margin-top:18px}
.minis .mini{margin:0}
.mini a{display:block;border-radius:14px;overflow:hidden;border:1px solid var(--line)}
.mini a:hover{border-color:var(--neon)}
.mini img{border:0;border-radius:0}
.mini h3{color:var(--text);margin-top:12px}
.mini figcaption{margin-top:0}
.mini figcaption p{font-size:.95rem;color:var(--text-dim);margin-top:4px}
.zap{display:grid;gap:30px;margin-top:20px}
.zap .mini{margin:0}
.aparelho{width:100%;max-width:360px;margin:0 auto;display:flex;flex-direction:column;gap:9px;background:#0D1511;border:1px solid var(--line);border-radius:22px;padding:18px 14px;font-size:.93rem;line-height:1.42}
.aparelho .quem-fala{align-self:center;font-size:.8rem;color:var(--text-dim);background:var(--surface);border-radius:999px;padding:4px 12px}
.aparelho .msg{max-width:88%;padding:9px 12px;border-radius:13px;background:var(--line);align-self:flex-start;border-top-left-radius:4px}
.aparelho .out{align-self:flex-end;background:#0F4A36;border-radius:13px;border-top-right-radius:4px}
.aparelho .t{display:block;text-align:right;font-size:.75rem;color:#A9BDB2;margin-top:2px}
.aparelho .summary{background:rgba(0,0,0,.25);border-radius:10px;padding:9px 11px;margin-top:7px;display:grid;gap:5px;font-size:.86rem}
.aparelho .row{display:flex;justify-content:space-between;gap:12px}
.aparelho .row b{text-align:right}
.aparelho .ok,.aparelho .link{color:var(--neon-bright)}
.no-app{margin-top:34px}
.fones{display:flex;gap:16px;overflow-x:auto;margin-top:14px;padding-bottom:10px;scroll-snap-type:x mandatory}
.fones figure{flex:0 0 200px;margin:0;scroll-snap-align:start}
@media(max-width:679px){
.mini a{aspect-ratio:4/3}
.mini img{width:168%;max-width:none}
.conversa img{width:205%;margin-left:-57%}
}
@media(min-width:680px){
.minis{grid-template-columns:1fr 1fr;gap:28px 22px}
.minis .mini:first-child:nth-last-child(odd){grid-column:1/-1}
.fones{display:grid;grid-template-columns:repeat(4,1fr);overflow:visible}
}
@media(min-width:900px){
.wrap{max-width:1040px}
.zap{grid-template-columns:340px 1fr;align-items:center;gap:36px}
}
"""

# Só da página de clínica: a conversa ao lado do título, a rotina com as telas e a largura maior.
CSS_CLINICA = """
.wrap{max-width:1040px}
.abre{display:grid;gap:34px;padding-bottom:18px}
.so-anuncio{color:var(--text-dim);font-size:.92rem;max-width:44ch}
.cena{position:relative;width:100%;max-width:400px;margin:8px auto 0;padding-bottom:50px}
.fone{border:1px solid var(--line);border-radius:22px;overflow:hidden;background:#0D1511}
.fone-topo{display:flex;justify-content:space-between;gap:10px;padding:13px 16px;background:var(--surface);border-bottom:1px solid var(--line);font-weight:600}
.fone-topo span{font-weight:400;color:var(--text-dim);font-size:.9rem}
.papo{display:flex;flex-direction:column;gap:9px;padding:16px 13px 62px;font-size:.95rem;line-height:1.42}
.papo p{margin:0;max-width:85%;padding:9px 12px;border-radius:13px;background:var(--line);align-self:flex-start;border-top-left-radius:4px}
.papo .zaq{align-self:flex-end;background:#0F4A36;border-radius:13px;border-top-right-radius:4px}
.papo time{display:block;text-align:right;font-size:.8rem;color:#A9BDB2;margin-top:2px}
.marcou{position:absolute;right:0;bottom:0;left:28px;display:grid;grid-template-columns:auto 1fr;column-gap:15px;align-items:center;background:var(--text);color:#0A0F0C;border-radius:15px;padding:14px 16px}
.marcou b{font-family:var(--display);font-weight:800;font-size:1.5rem;color:#0B6B45;grid-row:span 2}
.marcou span{font-size:.88rem;color:#42534A}
.rotina{display:grid;gap:34px;margin-top:20px}
.rotina .tela{height:330px;overflow:hidden;border:1px solid var(--neon-borda);background:var(--neon-fundo);border-radius:16px;padding:18px 18px 0;margin:0}
.rotina img{max-width:400px;margin:0 auto;border:0;border-radius:11px 11px 0 0}
.rotina h3{font-size:1.2rem}
.rotina .dim{margin-top:6px}
@media(min-width:760px){
.abre{grid-template-columns:1.1fr .9fr;align-items:center;gap:52px}
.rotina{grid-template-columns:1fr 1fr;gap:38px 28px}
}
"""

# A tabela "como é hoje / no Zaq" das páginas que entregam uma coisa pronta. No celular, cada linha vira um bloco.
CSS_COMPARA = """
.compara{width:100%;border-collapse:collapse;margin-top:26px;text-align:left}
.compara th,.compara td{padding:14px 18px 14px 0;border-bottom:1px solid var(--line);vertical-align:top}
.compara thead th{font-family:var(--display);font-size:1.08rem;padding-top:0}
.compara tbody th{font-weight:600;width:21%}
.compara td{color:var(--text-dim);width:33%}
.compara td+td{color:var(--text);width:46%;padding-right:0}
.compara thead th:last-child{color:var(--neon)}
.compara td span{display:none}
@media(max-width:640px){
.compara thead{display:none}
.compara tr,.compara th,.compara td{display:block;width:auto!important;padding:0;border:0}
.compara tr{border-bottom:1px solid var(--line);padding:16px 0}
.compara tbody th{font-family:var(--display);font-size:1.12rem}
.compara td{margin-top:8px}
.compara td span{display:block;font-size:.85rem;font-weight:600;color:var(--text-dim)}
.compara td+td span{color:var(--neon)}
}
"""

# Só da página da ficha: a escolha do modelo, os botões de baixar e a folha. No papel (Ctrl+P) sai só a ficha escolhida.
CSS_PAGINA_FICHA = """
.escolha{display:flex;flex-wrap:wrap;gap:10px;margin-top:22px}
.escolha a{padding:12px 20px;border-radius:999px;border:1px solid var(--neon-borda);color:var(--text);font-weight:600;text-decoration:none}
.escolha a:hover{border-color:var(--neon)}
.escolha a[aria-current]{background:var(--text);border-color:var(--text);color:#0A0F0C}
.modelo{padding:22px 0 14px;scroll-margin-top:70px}
.modelo[hidden]{display:none}
.modelo>.dim{margin-top:6px}
.baixar{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0 20px}
.baixar .cta{margin:0}
.cta.vazado{background:none;color:var(--text);border:1px solid var(--neon)}
.cta.vazado:hover{background:var(--neon-fundo)}
.moldura{position:relative;border-radius:10px;overflow:hidden}
.folha{padding:26px 28px 34px}
.recolhida{max-height:620px}
.recolhida::after{content:"";position:absolute;inset:auto 0 0;height:150px;background:linear-gradient(transparent,#fff 72%)}
.inteira{position:absolute;left:50%;bottom:20px;z-index:1;transform:translateX(-50%);font:600 1rem var(--body);padding:12px 20px;border-radius:999px;border:1px solid #0B6B45;background:#fff;color:#0B6B45;cursor:pointer;white-space:nowrap}
.inteira:hover{background:#EEF5F1}
.inteira:focus-visible{outline:2px solid #0B6B45;outline-offset:3px}
.lado{display:grid;gap:22px;margin-top:20px}
.lado figure{margin:0}
.lado h3{margin:0 0 10px}
.lado .quadro{aspect-ratio:760/738;overflow:hidden;border-radius:14px;border:1px solid var(--line);background:#fff}
.lado .quadro img{border:0;border-radius:0}
.lado .folha{padding:14px 18px;font-size:16px}
.lado .folha .f-escrever{margin-top:0}
.lado .folha .f-escrever p{font-weight:600}
.lado .folha .f-escrever+.f-escrever{margin-top:13px}
@media(min-width:760px){.lado{grid-template-columns:1fr 1fr}}
@media(max-width:560px){
.folha{padding:20px 16px 28px}
.escolha,.baixar{gap:8px}
.escolha a{flex:1 1 auto;text-align:center;padding:12px 10px;font-size:.93rem;white-space:nowrap}
.baixar .cta{flex:1 1 0;justify-content:center;padding:13px 8px;white-space:nowrap}
}
@media print{
nav,footer,.glow,.trilha,.eyebrow,h1,.sub,.escolha,.modelo>h2,.modelo>.dim,.baixar,.inteira,main section:not(.folha section),.fecha{display:none!important}
.wrap{max-width:none;padding:0}
header,.modelo{padding:0}
.moldura{overflow:visible;border-radius:0}
.recolhida{max-height:none}
.recolhida::after{display:none}
""" + CSS_PAPEL + """.folha{padding:0}
}
"""

# Só da página do código TUSS: a busca, o resultado e a lista do dia a dia.
CSS_TUSS = """
.busca{margin-top:24px}
.busca label{display:block;font-weight:600;margin-bottom:8px}
.busca input{width:100%;font:400 1.15rem var(--body);color:#0A0F0C;background:#fff;border:2px solid var(--neon);border-radius:14px;padding:16px 18px;-webkit-appearance:none;appearance:none}
.busca input::placeholder{color:#5C6B63}
.busca input:focus{outline:3px solid var(--neon-borda);outline-offset:2px}
.exemplos{display:flex;flex-wrap:wrap;align-items:center;gap:8px;margin-top:12px;color:var(--text-dim);font-size:.95rem}
.exemplos[hidden]{display:none}
.exemplos button{font:500 .95rem var(--body);color:var(--text);background:none;border:1px solid var(--neon-borda);border-radius:999px;padding:9px 14px;cursor:pointer}
.exemplos button:hover{border-color:var(--neon)}
.codigos{list-style:none;margin-top:6px}
.codigos li{display:grid;grid-template-columns:7.2rem 1fr auto;gap:4px 16px;align-items:center;padding:11px 0;border-bottom:1px solid var(--line)}
.codigos b{font-family:var(--mono);font-weight:500;font-size:1.08rem;color:var(--neon-bright)}
.codigos small{display:block;color:var(--text-dim);font-size:.88rem}
.copiar{font:600 .92rem var(--body);color:var(--text);background:var(--surface);border:1px solid var(--neon-borda);border-radius:999px;padding:10px 16px;cursor:pointer;min-width:6.6rem}
.copiar:hover{border-color:var(--neon)}
.copiar.foi{background:var(--neon);border-color:var(--neon);color:#04150C}
.exemplos button:focus-visible,.copiar:focus-visible{outline:2px solid var(--neon);outline-offset:3px}
#achados{min-height:3.2rem;margin-top:18px}
#achados p{margin:0;color:var(--text-dim)}
.grupos{margin-top:14px}
.grupos summary{font-size:1.08rem}
.grupos details{padding:15px 0}
.fonte{font-size:.92rem;color:var(--text-dim)}
@media(max-width:600px){
.codigos li{grid-template-columns:1fr auto}
.codigos span{grid-column:1/-1;grid-row:2}
}
"""

FONTES = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,700;12..96,800&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">'
)


def json_ld(obj) -> str:
    # Escapa "</" pra nenhum texto fechar o <script> antes da hora.
    corpo = json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/ld+json">{corpo}</script>'


def schema_pagina(slug: str, nome_trilha: str, perguntas) -> str:
    url = f"{SITE}/{slug}.html"
    grafo = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Zaq", "item": SITE},
                    {"@type": "ListItem", "position": 2, "name": nome_trilha, "item": url},
                ],
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": r}}
                    for q, r in perguntas
                ],
            },
        ],
    }
    return json_ld(grafo)


def bloco_perguntas(perguntas) -> str:
    itens = "\n".join(
        f"<details><summary>{e(q)}</summary><p>{e(r)}</p></details>" for q, r in perguntas
    )
    return f'<section id="perguntas"><h2>Perguntas frequentes</h2>\n{itens}\n</section>'


def bloco_ia() -> str:
    itens = "\n".join(f"<div><h3>{e(t)}</h3><p>{e(d)}</p></div>" for t, d in IA_ITENS)
    return f'<section id="ia"><h2>Onde a IA trabalha por você</h2>\n<div class="ia">\n{itens}\n</div>\n<p class="dim">Mais detalhes em <a href="/{PAGINA_IA["slug"]}.html">agente de IA para WhatsApp</a>.</p></section>'


def conversa_clinica() -> str:
    falas = "\n".join(
        f'<p class="{quem}">{e(txt)}<time>{hora}</time></p>' for quem, txt, hora in CLINICA["conversa"]
    )
    return f"""<div class="cena">
<div class="fone"><div class="fone-topo">Sua clínica<span>seg, 22:04</span></div>
<div class="papo">
{falas}
</div></div>
<div class="marcou"><b>9:00</b><strong>Luana Torres</strong><span>Já está na agenda de quinta</span></div>
</div>"""


def bloco_perto(ramo: str = "") -> str:
    a_quem, entende, aprende, sua = PERTO[ramo]
    artigo = "o seu" if sua == "hospital" else "a sua"
    passos = [
        ("Antes de começar", f"A gente ajusta o Zaq {a_quem}", entende),
        ("Na virada", "Traz os dados e treina a equipe", aprende),
        ("No dia a dia", "Acompanha e continua ajustando", f"Travou, a sua equipe chama e fala com gente. Faltou alguma coisa para {artigo} {sua}, a gente avalia e constrói."),
    ]
    fases = "\n".join(
        f'<li><p class="quando">{e(q)}</p><h3>{e(t)}</h3><p class="dim">{e(d)}</p></li>' for q, t, d in passos
    )
    return f"""<section id="acompanhamento"><h2>Você não fica sozinho com o sistema</h2>
<p class="dim">Sistema parado é dinheiro jogado fora. Por isso a nossa equipe fica junto até a sua usar o Zaq de verdade, e continua por perto depois.</p>
<ol class="fases">
{fases}
</ol></section>"""


def bloco_rotina() -> str:
    telas = "\n".join(
        f'<div><figure class="tela"><img src="/app/{img}" alt="{e(alt)}" width="{larg}" height="{alt_px}" loading="lazy"></figure><h3>{e(t)}</h3><p class="dim">{e(d)}</p></div>'
        for img, larg, alt_px, alt, t, d in CLINICA["rotina"]
    )
    return f"""<section id="rotina"><h2>O que muda na rotina da clínica</h2>
<div class="rotina">
{telas}
</div>
<p class="dim">E ao lado de cada conversa a IA sugere a resposta, resume e mostra o próximo passo. Mais detalhes em <a href="/{PAGINA_IA["slug"]}.html">agente de IA para WhatsApp</a>. As telas são do sistema, com pacientes inventados.</p>
<p class="dim">Ainda usa papel? Baixe grátis a <a href="/{PAGINA_FICHA["slug"]}.html">ficha de anamnese pronta</a>, em Word ou PDF. Atende convênio? Ache o <a href="/{PAGINA_TUSS["slug"]}.html">código TUSS</a> pelo nome.</p></section>"""


def bloco_troca(ramo: str) -> str:
    def itens(lista: list[str]) -> str:
        return "".join(f"<li>{e(i)}</li>" for i in lista)

    vem, nao_vem = TROCA[ramo]

    return f"""<section id="troca"><h2>Já usa outro sistema? A gente ajuda a trazer</h2>
<div class="troca">
<div><h3>O que costuma vir</h3><ul>{itens(vem)}</ul></div>
<div><h3>O que não vem</h3><ul>{itens(nao_vem)}</ul></div>
</div>
<p class="dim">Depende do que o seu sistema deixa exportar. A gente confere isso antes de você decidir.</p></section>"""


def script_anuncio(ramo: str, grupos: str = "A-D") -> str:
    """Quem vem do anúncio do Google fala com a IA do número oficial, com a mensagem que diz de onde veio.

    O link do anúncio leva utm_source=google&utm_medium=cpc; o gclid e os irmãos dele cobrem a marcação
    automática. Sem script, ou vindo de outro lugar, o botão fica como o HTML já traz: o WHATS.

    O utm_content vem do endereço, que qualquer um edita: só as letras de `grupos` entram no código.
    """
    if CONVERSAO_GOOGLE and not re.fullmatch(r"AW-\d+/[\w-]+", CONVERSAO_GOOGLE):
        raise SystemExit("CONVERSAO_GOOGLE fora do formato AW-000000000/rotulo")
    destino = json.dumps(link_whats(ANUNCIO_MSG[ramo] + " ", WHATS_ANUNCIO))
    return f"""<script>
(function(){{
  var q=new URLSearchParams(location.search);
  var anuncio=q.has('gclid')||q.has('gbraid')||q.has('wbraid')||(q.get('utm_source')==='google'&&q.get('utm_medium')==='cpc');
  if(!anuncio)return;
  var grupo=(q.get('utm_content')||'').toUpperCase();
  var codigo='[#{CODIGO_ANUNCIO}'+(/^[{grupos}]$/.test(grupo)?grupo:'')+']';
  var botoes=document.querySelectorAll('a[href^="https://wa.me/"]');
  botoes.forEach(function(a){{
    a.href={destino}+encodeURIComponent(codigo);
    a.textContent=a.textContent.replace('orçamento','demonstração');
  }});
  document.querySelectorAll('.so-anuncio').forEach(function(p){{p.hidden=false}});
{medicao_google()}}})();
</script>
"""


def bloco_telas(ramo: str) -> str:
    """As outras telas do ramo, em miniatura. O toque abre a tela inteira; no celular a miniatura mostra só o começo dela,
    maior, porque a tela de computador inteira não se lê em 340 pontos."""
    telas = "\n".join(
        f'<figure class="mini"><a href="/app/{img}" target="_blank" rel="noopener" title="Abrir a tela inteira">'
        f'<img src="/app/{img}" alt="{e(alt)}" width="{larg}" height="{alt_px}" loading="lazy"></a>'
        f"<figcaption><h3>{e(titulo)}</h3><p>{e(texto)}</p></figcaption></figure>"
        for img, alt, titulo, texto in TELAS[ramo]
        for larg, alt_px in [TELA_TAM if img != "tela-clinica-agenda.webp" else (960, 597)]
    )
    return f"""<section id="telas"><h2>Mais telas por dentro</h2>
<p class="dim">Toque numa tela para ver inteira. São do sistema, com empresa e pessoas inventadas.</p>
<div class="minis">
{telas}
</div></section>"""


def bloco_whatsapp(ramo: str, para: str, conversa: str) -> str:
    """Embaixo da página: a conversa como o cliente vê no celular e a mesma casa vista por quem atende."""
    app = ""
    if ramo in APP_RAMOS:
        fones = "\n".join(
            f'<figure><img src="/app/{img}" alt="{e(alt)}" width="560" height="1212" loading="lazy"><figcaption>{e(leg)}</figcaption></figure>'
            for img, alt, leg in APP_TELAS
        )
        app = f"""
<h3 class="no-app">E no celular da sua equipe</h3>
<div class="fones">
{fones}
</div>"""
    return f"""<section id="whatsapp"><h2>No WhatsApp, funciona assim</h2>
<div class="zap">
<div class="aparelho">
{conversa}
</div>
<figure class="mini conversa"><a href="/app/zap-{ramo}.webp" target="_blank" rel="noopener" title="Abrir a tela inteira"><img src="/app/zap-{ramo}.webp" alt="Tela de atendimento do Zaq para {e(para)}: a lista de conversas, a conversa aberta e a resposta sugerida pela IA" width="{TELA_TAM[0]}" height="{TELA_TAM[1]}" loading="lazy"></a>
<figcaption><h3>E é isto que a sua equipe vê</h3><p>Todas as conversas num lugar só. Ao lado, a IA sugere a resposta, resume a conversa e diz o que a pessoa quer.</p></figcaption></figure>
</div>{app}</section>"""


def medicao_google() -> str:
    """Conta no Google Ads o toque no WhatsApp. Vazio enquanto não há conversão criada na conta."""
    if not CONVERSAO_GOOGLE:
        return ""
    etiqueta = CONVERSAO_GOOGLE.split("/")[0]
    return f"""  window.dataLayer=window.dataLayer||[];
  function gtag(){{dataLayer.push(arguments)}}
  gtag('js',new Date());gtag('config','{etiqueta}');
  var s=document.createElement('script');s.async=true;s.src='https://www.googletagmanager.com/gtag/js?id={etiqueta}';document.head.appendChild(s);
  botoes.forEach(function(a){{a.addEventListener('click',function(){{gtag('event','conversion',{{send_to:'{CONVERSAO_GOOGLE}'}})}})}});
"""


def bloco_numeros() -> str:
    nums, nota = ler_numeros_da_home()
    cartoes = "\n".join(f"<div><b>{sem_tags(v)}</b><span>{sem_tags(l)}</span></div>" for v, l in nums)
    return f'<section id="numeros"><h2>O Zaq hoje</h2>\n<div class="nums">\n{cartoes}\n</div>\n<p class="nota">{e(nota)}</p></section>'


def bloco_ramos(exceto: str | None = None) -> str:
    links = "\n".join(
        f'<a href="/{r["slug"]}.html">{e(r["nome"])}</a>' for r in RAMOS if r["id"] != exceto
    )
    return f'<section id="ramos"><h2>O Zaq em outros ramos</h2>\n<div class="ramos">\n{links}\n</div></section>'


FECHO = ("Me conta o seu ramo.", "Uma mensagem no WhatsApp e a gente te mostra o Zaq falando a sua língua. Cada negócio é um orçamento, por escrito.")


def pagina(*, slug, titulo, descricao, eyebrow, h1, abertura, corpo, perguntas, msg, nome_trilha,
           css_extra="", ao_lado="", fecho=FECHO, no_fim="", acao="") -> str:
    """`acao` é o que vai embaixo do título no lugar do botão do WhatsApp, em página que entrega outra coisa primeiro."""
    url = f"{SITE}/{slug}.html"
    zap = link_whats(msg)
    acao = acao or f'<a class="cta" href="{e(zap)}" target="_blank" rel="noopener">Pedir orçamento no WhatsApp →</a>'
    topo = f"""<p class="eyebrow">{e(eyebrow)}</p>
<h1>{e(h1)}</h1>
<p class="sub">{e(abertura)}</p>
{acao}"""
    if ao_lado:
        topo = f'<div class="abre"><div>\n{topo}\n<p class="so-anuncio" hidden>{e(ANUNCIO_AVISO)}</p>\n</div>\n{ao_lado}\n</div>'
    elif no_fim:
        topo += f'\n<p class="so-anuncio" hidden>{e(ANUNCIO_AVISO)}</p>'
    return f"""<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(titulo)}</title>
<meta name="description" content="{e(descricao)}">
<link rel="canonical" href="{url}">
<meta property="og:title" content="{e(titulo)}">
<meta property="og:description" content="{e(descricao)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/og.png">
<meta property="og:locale" content="pt_BR">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
{FONTES}
{schema_pagina(slug, nome_trilha, perguntas)}
<style>{CSS}{css_extra}</style>
</head>
<body>
<!-- Gerado por ferramentas/gerar_paginas_seo.py: edite lá, não aqui. -->
<div class="glow" aria-hidden="true"></div>
<nav><div class="wrap nav-in"><a class="logo" href="/"><span class="mark">Z</span>Zaq</a><a class="nav-cta" href="{e(zap)}" target="_blank" rel="noopener">Pedir orçamento</a></div></nav>
<header><div class="wrap">
<p class="trilha"><a href="/">Zaq</a> › {e(nome_trilha)}</p>
{topo}
</div></header>
<main><div class="wrap">
{corpo}
{bloco_perguntas(perguntas)}
<div class="fecha"><h2>{e(fecho[0])}</h2><p class="dim">{e(fecho[1])}</p><a class="cta" href="{e(zap)}" target="_blank" rel="noopener">Falar no WhatsApp →</a></div>
</div></main>
<footer><div class="wrap"><p><b>Zaq</b> · sistema com IA no WhatsApp · feito em Teresina, Piauí 🇧🇷</p><p><a href="/">início</a> · <a href="/{PAGINA_IA["slug"]}.html">agente de IA para WhatsApp</a> · <a href="/{PAGINA_TERESINA["slug"]}.html">Teresina</a> · <a href="/atualizacoes.html">o que mudou</a> · <a href="/seja-parceiro.html">seja parceiro</a> · <a href="https://app.zaq-ia.com/login">entrar</a></p></div></footer>
{no_fim}</body>
</html>
"""


def pagina_ramo(r: dict, home: dict, conversas: dict[str, str]) -> str:
    dados = home[r["id"]]
    clinica = r["id"] == "clinica"
    para = r.get("para") or r["nome"].lower()
    itens = "\n".join(f"<li>{i}</li>" for i in dados["itens"])  # já é HTML revisado da home
    corpo = f"""<section id="recursos"><h2>O que o Zaq faz para {e(para)}</h2>
<p class="dim">{e(sem_tags(dados["frase"]))} Para {e(sem_tags(dados["quem"]))}.</p>
<ul class="lista">
{itens}
</ul>
<figure><img src="{e(dados["img"])}" alt="{e(dados["img_alt"])}" width="{dados["img_tam"][0]}" height="{dados["img_tam"][1]}" loading="lazy"><figcaption>{e(dados["img_alt"])}</figcaption></figure>
</section>
{bloco_telas(r["id"])}
{bloco_rotina() if clinica else bloco_perto(r["id"]) + chr(10) + bloco_ia()}
{bloco_troca(r["id"])}
{bloco_numeros()}
{bloco_whatsapp(r["id"], para, conversas[r["id"]])}
{bloco_ramos(exceto=r["id"])}"""
    proprio = {"css_extra": CSS_RAMO}
    if clinica:
        corpo = f"{bloco_perto(r['id'])}\n{corpo}"
        proprio = {"css_extra": CSS_RAMO + CSS_CLINICA, "ao_lado": conversa_clinica(), "fecho": CLINICA["fecho"], "no_fim": script_anuncio(r["id"])}
    elif r["id"] in ANUNCIO_MSG:
        proprio = {"css_extra": CSS_RAMO + CSS_ANUNCIO, "no_fim": script_anuncio(r["id"])}
    return pagina(
        slug=r["slug"], titulo=r["titulo"], descricao=r["descricao"], eyebrow=f"Zaq para {para}",
        h1=r["h1"], abertura=r["abertura"], corpo=corpo, perguntas=r["perguntas"] + PERGUNTAS_GERAIS,
        msg=r["msg"], nome_trilha=r["nome"], **proprio,
    )


def pagina_ia() -> str:
    p = PAGINA_IA
    itens = "\n".join(f"<li><b>{e(t)}.</b> {e(d)}</li>" for t, d in IA_ITENS)
    corpo = f"""<section id="o-que-faz"><h2>O que o agente de IA do Zaq faz</h2>
<ul class="lista">
{itens}
</ul></section>
<section id="por-ramo"><h2>A mesma IA, com as palavras do seu ramo</h2>
<p class="dim">Clínica não tem “festa”, buffet não tem “paciente”, ótica não tem “lote”. Cada ramo tem as suas telas, as suas palavras e os seus números.</p>
<div class="ramos">
{chr(10).join(f'<a href="/{r["slug"]}.html">{e(r["nome"])}</a>' for r in RAMOS)}
</div></section>
{bloco_perto()}
{bloco_numeros()}"""
    return pagina(
        slug=p["slug"], titulo=p["titulo"], descricao=p["descricao"], eyebrow="Atendimento automático no WhatsApp",
        h1=p["h1"], abertura=p["abertura"], corpo=corpo, perguntas=p["perguntas"] + PERGUNTAS_GERAIS,
        msg="Oi! Quero conhecer a IA do Zaq pra minha empresa", nome_trilha="Agente de IA para WhatsApp",
    )


def pagina_teresina() -> str:
    p = PAGINA_TERESINA
    corpo = f"""<section id="ramos-teresina"><h2>Para cada ramo, a sua página</h2>
<p class="dim">Escolha o seu ramo para ver o que o Zaq faz nele.</p>
<div class="ramos">
{chr(10).join(f'<a href="/{r["slug"]}.html">{e(r["nome"])}</a>' for r in RAMOS)}
</div></section>
{bloco_perto()}
{bloco_ia()}
{bloco_numeros()}
<section id="comeca"><h2>Três conversas. Nenhum formulário.</h2>
<ul class="lista">
<li><b>Você conta o seu ramo.</b> No WhatsApp mesmo: o que vende, quantas pessoas, como o cliente chega hoje.</li>
<li><b>A gente monta o Zaq para você.</b> Com as palavras do seu ramo, os seus números e o seu WhatsApp conectado.</li>
<li><b>Você acompanha de onde estiver.</b> O painel na mesa, o app no bolso, e o Zaq te avisando do que importa.</li>
</ul></section>"""
    perguntas = p["perguntas"] + PERGUNTAS_GERAIS[:2]
    return pagina(
        slug=p["slug"], titulo=p["titulo"], descricao=p["descricao"], eyebrow="Teresina · Piauí",
        h1=p["h1"], abertura=p["abertura"], corpo=corpo, perguntas=perguntas,
        msg="Oi! Sou de Teresina e quero um orçamento do Zaq", nome_trilha="Teresina",
    )


def tabela_compara(itens, coluna: str, rotulo: str) -> str:
    """`itens` é (momento, como é sem o Zaq, como é no Zaq); `rotulo` é o nome da coluna no celular."""
    linhas = "\n".join(
        f'<tr><th scope="row">{e(quando)}</th><td><span>{e(rotulo)}</span>{e(antes)}</td><td><span>No Zaq</span>{e(zaq)}</td></tr>'
        for quando, antes, zaq in itens
    )
    return f"""<table class="compara"><thead><tr><th></th><th>{e(coluna)}</th><th>No Zaq</th></tr></thead>
<tbody>
{linhas}
</tbody></table>"""


def pagina_ficha() -> str:
    p = PAGINA_FICHA
    modelos = "\n".join(
        f"""<article class="modelo" id="{f["id"]}"><h2>{e(f["nome"])}</h2>
<p class="dim">{e(f["para"])}</p>
<div class="baixar"><a class="cta" href="/fichas/{f["arquivo"]}.pdf" download>Baixar em PDF</a><a class="cta vazado" href="/fichas/{f["arquivo"]}.docx" download>Baixar em Word</a></div>
<div class="moldura"><div class="folha">{ficha_html(f)}</div></div></article>"""
        for f in FICHAS
    )
    img, larg, alt_px, alt = next(t[:4] for t in CLINICA["rotina"] if t[0] == "clinica-prontuario.webp")
    escolha = "".join(f'<a href="#{f["id"]}">{e(f["nome"])}</a>' for f in FICHAS)

    def lista(itens) -> str:
        return '<ul class="lista">\n' + "\n".join(f"<li><b>{e(t)}</b> {e(d)}</li>" for t, d in itens) + "\n</ul>"

    em_branco = "".join(f'<div class="f-escrever"><p>{t}</p>{"<hr>" * n}</div>' for t, n in (("Exame", 3), ("Avaliação e hipótese", 3), ("Conduta", 5)))
    corpo = f"""{modelos}
<section id="no-zaq"><h2>E se a ficha se preenchesse durante a consulta?</h2>
<p class="dim">No Zaq, o profissional conversa com o paciente, a IA escreve o rascunho e ele revisa.</p>
<div class="lado">
<div><h3>No papel</h3><div class="quadro"><div class="folha">{em_branco}</div></div></div>
<div><h3>No Zaq, depois da conversa</h3><figure class="quadro"><img src="/app/{img}" alt="{e(alt)}" width="{larg}" height="{alt_px}" loading="lazy"></figure></div>
</div>
{tabela_compara(p["comparacao"], "Ficha de papel", "No papel")}
<p class="dim">Veja as telas e o que mais ele faz em <a href="/{RAMOS[0]["slug"]}.html">sistema para clínica</a>. A tela é do sistema, com paciente inventado.</p></section>
<section id="como-usar"><h2>Como usar a ficha</h2>
{lista(p["usar"])}</section>"""
    # Sem script, as três fichas aparecem inteiras, uma embaixo da outra, e os botões do topo levam a cada uma.
    script = """<script>
(function(){
  var modelos=[].slice.call(document.querySelectorAll('.modelo')),botoes=[].slice.call(document.querySelectorAll('.escolha a'));
  function mostrar(id){
    if(!modelos.some(function(m){return m.id===id}))id=modelos[0].id;
    modelos.forEach(function(m){m.hidden=m.id!==id});
    botoes.forEach(function(b){if(b.hash==='#'+id)b.setAttribute('aria-current','true');else b.removeAttribute('aria-current')});
  }
  botoes.forEach(function(b){b.addEventListener('click',function(ev){ev.preventDefault();history.replaceState(null,'',b.hash);mostrar(b.hash.slice(1))})});
  window.addEventListener('hashchange',function(){mostrar(location.hash.slice(1))});
  modelos.forEach(function(m){
    var moldura=m.querySelector('.moldura'),b=document.createElement('button');
    b.type='button';b.className='inteira';b.textContent='Ver a ficha inteira';
    b.addEventListener('click',function(){moldura.classList.remove('recolhida');b.remove()});
    moldura.classList.add('recolhida');moldura.appendChild(b);
  });
  mostrar(location.hash.slice(1));
})();
</script>
"""
    return pagina(
        slug=p["slug"], titulo=p["titulo"], descricao=p["descricao"], eyebrow="Modelo grátis, sem cadastro",
        h1=p["h1"], abertura=p["abertura"], corpo=corpo, perguntas=p["perguntas"], fecho=p["fecho"],
        msg="Oi! Peguei a ficha de anamnese no site e quero conhecer o Zaq para a minha clínica",
        nome_trilha="Ficha de anamnese", acao=f'<div class="escolha">{escolha}</div>',
        css_extra=CSS_FICHA + CSS_COMPARA + CSS_PAGINA_FICHA + CSS_ANUNCIO, no_fim=script + script_anuncio("ficha", "E"),
    )


def linha_codigo(codigo: str, nome: str) -> str:
    return f'<li><b>{codigo}</b><span>{e(nome)}</span><button type="button" class="copiar" data-codigo="{codigo}" aria-label="Copiar o código {codigo}">Copiar</button></li>'


def pagina_tuss() -> str:
    p, tabela = PAGINA_TUSS, codigos_tuss.ler()
    grupos = "\n".join(
        f"<details{' open' if i == 0 else ''}><summary>{e(nome)}</summary><ul class=\"codigos\">\n"
        + "\n".join(linha_codigo(c, tabela[c]) for c in codigos) + "\n</ul></details>"
        for i, (nome, codigos) in enumerate(codigos_tuss.DIA_A_DIA)
    )
    exemplos = "".join(f'<button type="button">{e(x)}</button>' for x in p["exemplos"])
    acao = f"""<div class="busca"><label for="q">Nome do procedimento ou código</label>
<input id="q" type="search" placeholder="Ex.: ultrassom do abdome" autocomplete="off" autocapitalize="off" spellcheck="false" enterkeyhint="search">
<div class="exemplos"><span>Experimente:</span>{exemplos}</div></div>"""
    corpo = f"""<section id="resultado" hidden><h2>Resultado</h2><div id="achados" aria-live="polite"></div></section>
<section id="dia-a-dia"><h2>Códigos do dia a dia da clínica</h2>
<div class="grupos">
{grupos}
</div>
<p class="fonte">Fonte: ANS, Padrão TISS, tabela 22, versão {codigos_tuss.VERSAO}, com {f"{len(tabela):,}".replace(",", ".")} códigos. Os códigos e os nomes estão como a ANS publica (licença CC BY-ND 3.0). <a href="https://www.gov.br/ans/pt-br/assuntos/prestadores/padrao-para-troca-de-informacao-de-saude-suplementar-2013-tiss/codigos-da-tuss" target="_blank" rel="noopener">Ver no site da ANS</a>.</p></section>
<section id="convenio"><h2>Achar o código é a parte fácil. E o resto da guia?</h2>
<p class="dim">O Zaq cuida do convênio da autorização até a conferência do que o plano pagou.</p>
{tabela_compara(p["comparacao"], "Na mão", "Na mão")}
<p class="dim">E a IA atende no WhatsApp e marca a consulta, com a agenda, o prontuário e o caixa no mesmo lugar. Veja em <a href="/{RAMOS[0]["slug"]}.html">sistema para clínica</a> e <a href="/{RAMOS[1]["slug"]}.html">sistema para policlínica</a>.</p></section>"""
    sinonimos = json.dumps([list(x) for x in codigos_tuss.SINONIMOS], ensure_ascii=False, separators=(",", ":"))
    primeiros = json.dumps([c for _, cs in codigos_tuss.DIA_A_DIA for c in cs], separators=(",", ":"))
    script = r"""<script>
(function(){
  var SINONIMOS=__SINONIMOS__,PRIMEIROS=__PRIMEIROS__,ARQUIVO='/__ARQUIVO__',QUANTOS=30;
  var campo=document.getElementById('q'),secao=document.getElementById('resultado'),achados=document.getElementById('achados'),dia=document.getElementById('dia-a-dia');
  var tabela=null,pedido=null,espera=0;
  function limpo(t){return t.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'').replace(/["“”]/g,'').replace(/\s+/g,' ').trim()}
  function carregar(){
    if(!pedido)pedido=fetch(ARQUIVO).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(l){
      tabela=l.map(function(x){return{c:x[0],t:x[1],fim:x[2],b:' '+limpo(x[1]).replace(/[^a-z0-9.\/-]+/g,' ').replace(/([a-z0-9])[-\/](?=[a-z0-9])/g,'$1 ')+' '}});
    }).catch(function(){pedido=null;throw 0});
    return pedido;
  }
  var VAZIAS=/^(de|da|do|das|dos|e|a|o|as|os|em|no|na|nos|nas|com|para|por|ao|um|uma|exame|exames|codigo|tuss|tabela|qual)$/;
  // palavra que a ANS quase nunca põe no nome: só vale quando está sozinha
  var FRACAS=/^(cirurgia|operacao|medico|medica|completo|completa|simples|teste)$/;
  // cada palavra vira uma lista de alternativas: a que a pessoa escreveu e a que a ANS usa
  function termos(q){
    var saem=[],fracas=[];
    q=' '+q+' ';
    SINONIMOS.forEach(function(s){
      s[0].split('|').forEach(function(de){
        var i;
        while((i=q.indexOf(' '+de+' '))>=0){
          s[1].split(' ').forEach(function(alt){saem.push(alt.split('|').map(function(a){return a==='*'?de:a}))});
          q=q.slice(0,i)+' '+q.slice(i+de.length+1);
        }
      });
    });
    q.replace(/([a-z0-9])[-\/](?=[a-z0-9])/g,'$1 ').replace(/[^a-z0-9. ]/g,' ').split(' ').forEach(function(w){
      if(!w||VAZIAS.test(w))return;
      if(w.length>4&&/s$/.test(w))w=w.slice(0,-1);
      var alts=w.length===1?['='+w,w]:w.length>5&&/[aeo]$/.test(w)?[w,w.slice(0,-1)]:[w];
      (FRACAS.test(w)?fracas:saem).push(alts);
    });
    return saem.length?saem:fracas;
  }
  function onde(b,alt){return alt.charAt(0)==='='?b.indexOf(' '+alt.slice(1)+' '):b.indexOf(' '+alt)}
  // o que a clínica usa todo dia vem na frente, na ordem da lista
  function vez(c){var i=PRIMEIROS.indexOf(c);return i<0?0:20-i/8}
  function procurar(texto){
    var q=limpo(texto),num=q.replace(/[.\s-]/g,'');
    if(/^\d{3,}$/.test(num))return{l:tabela.filter(function(x){return x.c.indexOf(num)===0}).sort(function(a,b){return vez(b.c)-vez(a.c)}),todas:true};
    var ts=termos(q),r=[],melhor=0;
    if(!ts.length)return{l:[],todas:true};
    tabela.forEach(function(x){
      var n=0,p=0;
      ts.forEach(function(alts){
        for(var i=0;i<alts.length;i++){
          var k=onde(x.b,alts[i]);
          if(k>=0){n++;p+=(k===0?14:0)+(i===0?5:0)-Math.min(k,60)/12;break}
        }
      });
      if(!n)return;
      p+=vez(x.c);
      if(n>melhor)melhor=n;
      r.push({x:x,n:n,p:p-(vez(x.c)?0:x.t.length/14)});
    });
    r=r.filter(function(y){return y.n===melhor}).sort(function(a,b){return b.p-a.p});
    return{l:r.map(function(y){return y.x}),todas:melhor===ts.length};
  }
  function linha(x){
    var li=document.createElement('li'),b=document.createElement('b'),s=document.createElement('span'),k=document.createElement('button');
    b.textContent=x.c;s.textContent=x.t;
    if(x.fim){
      var f=x.fim.split('-').reverse().join('/'),n=document.createElement('small');
      n.textContent=(new Date(x.fim+'T23:59:59')<new Date()?'Saiu da tabela em ':'Vale até ')+f;s.appendChild(n);
    }
    k.type='button';k.className='copiar';k.textContent='Copiar';k.setAttribute('data-codigo',x.c);k.setAttribute('aria-label','Copiar o código '+x.c);
    li.appendChild(b);li.appendChild(s);li.appendChild(k);
    return li;
  }
  function aviso(t){var p=document.createElement('p');p.textContent=t;achados.appendChild(p)}
  function mostrar(){
    var q=campo.value.trim();
    secao.hidden=!q;dia.hidden=!!q;
    document.querySelector('.exemplos').hidden=!!q;   // no celular, o resultado sobe para perto do teclado
    achados.textContent='';
    if(!q)return;
    if(!tabela){
      aviso('Abrindo a tabela...');
      carregar().then(mostrar,function(){achados.textContent='';aviso('A tabela não abriu. Confira a internet e escreva de novo.')});
      return;
    }
    if(q.length<2){aviso('Escreva mais uma letra.');return}
    var r=procurar(q),n=r.l.length;
    if(!n){aviso('Nada com esse nome. Tente outra palavra, ou só a parte principal: "joelho", "tórax", "glicose".');return}
    if(!r.todas)aviso('Não achei com todas as palavras. O mais perto disso:');
    else aviso(n===1?'1 código':n<=QUANTOS?n+' códigos':'Os '+QUANTOS+' primeiros de '+n.toLocaleString('pt-BR')+'. Escreva mais uma palavra para chegar mais perto.');
    var ul=document.createElement('ul');ul.className='codigos';
    r.l.slice(0,QUANTOS).forEach(function(x){ul.appendChild(linha(x))});
    achados.appendChild(ul);
  }
  campo.addEventListener('focus',function(){carregar().catch(function(){})});
  campo.addEventListener('input',function(){clearTimeout(espera);espera=setTimeout(mostrar,120)});
  campo.addEventListener('keydown',function(ev){if(ev.key==='Enter'){clearTimeout(espera);mostrar();campo.blur()}});
  document.querySelector('.exemplos').addEventListener('click',function(ev){if(ev.target.tagName==='BUTTON'){campo.value=ev.target.textContent;mostrar()}});
  document.addEventListener('click',function(ev){
    var b=ev.target.closest&&ev.target.closest('.copiar');
    if(!b)return;
    var c=b.getAttribute('data-codigo');
    function foi(){b.textContent='Copiado';b.classList.add('foi');setTimeout(function(){b.textContent='Copiar';b.classList.remove('foi')},1600)}
    function naMao(){var t=document.createElement('textarea');t.value=c;t.style.position='fixed';t.style.opacity='0';document.body.appendChild(t);t.select();var ok=document.execCommand('copy');t.remove();if(ok)foi()}
    if(navigator.clipboard)navigator.clipboard.writeText(c).then(foi,naMao);else naMao();
  });
  if(campo.value)mostrar();
})();
</script>
""".replace("__SINONIMOS__", sinonimos).replace("__PRIMEIROS__", primeiros).replace("__ARQUIVO__", codigos_tuss.ARQUIVO)
    return pagina(
        slug=p["slug"], titulo=p["titulo"], descricao=p["descricao"], eyebrow="Busca grátis, sem cadastro",
        h1=p["h1"], abertura=p["abertura"], corpo=corpo, perguntas=p["perguntas"], fecho=p["fecho"],
        msg="Oi! Usei a busca de código TUSS no site e quero conhecer o Zaq para a minha clínica",
        nome_trilha="Código TUSS", acao=acao, css_extra=CSS_COMPARA + CSS_TUSS + CSS_ANUNCIO,
        no_fim=script + script_anuncio("tuss", "F"),
    )


def sitemap(paginas: list[str]) -> str:
    urls = [f"{SITE}/"] + [f"{SITE}/{s}.html" for s in paginas] + [
        f"{SITE}/atualizacoes.html",
        f"{SITE}/seja-parceiro.html",
    ]
    corpo = "\n".join(f"  <url><loc>{u}</loc><lastmod>{HOJE}</lastmod></url>" for u in urls)
    return f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{corpo}\n</urlset>\n'


def llms_txt() -> str:
    nums, nota = ler_numeros_da_home()
    linhas_nums = "\n".join(f"- {sem_tags(v)}: {sem_tags(l)}" for v, l in nums)
    ramos = "\n".join(f"- [{r['nome']}]({SITE}/{r['slug']}.html): {r['descricao']}" for r in RAMOS)
    return f"""# Zaq

> Sistema com IA no WhatsApp para empresas, feito em Teresina, Piauí, Brasil. Junta atendimento, funil de vendas (CRM), agenda, equipe e financeiro, com as telas e as palavras de cada ramo. A IA atende o primeiro contato no WhatsApp, qualifica, marca na agenda e passa para o vendedor.

Preço sob orçamento (setup mais mensalidade), sem plano de prateleira. Contato pelo WhatsApp: https://wa.me/{WHATS}

## Páginas principais

- [Início]({SITE}/)
- [Agente de IA para WhatsApp]({SITE}/{PAGINA_IA['slug']}.html)
- [IA para empresas em Teresina]({SITE}/{PAGINA_TERESINA['slug']}.html)
- [Ficha de anamnese grátis]({SITE}/{PAGINA_FICHA['slug']}.html): modelos em Word e PDF para consulta geral, estética e podologia
- [Busca de código TUSS]({SITE}/{PAGINA_TUSS['slug']}.html): a tabela 22 da ANS ({codigos_tuss.VERSAO_TXT}), pelo nome do dia a dia ou pelo código
- [O que mudou no Zaq]({SITE}/atualizacoes.html)

## Ramos

{ramos}

## Números ({nota})

{linhas_nums}
"""


def main() -> None:
    home = ler_ramos_da_home()
    conversas = ler_conversas_da_home()
    faltando = {r["id"] for r in RAMOS} - set(home)
    if faltando:
        raise SystemExit(f"ramos sem bloco na home: {sorted(faltando)}")
    sem_texto = [r["id"] for r in RAMOS if r["id"] not in PERTO or r["id"] not in TROCA or r["id"] not in TELAS]
    if sem_texto:
        raise SystemExit(f"ramos sem acompanhamento (PERTO), troca de sistema (TROCA) ou telas (TELAS): {sem_texto}")
    gerados = []
    for r in RAMOS:
        (RAIZ / f"{r['slug']}.html").write_text(pagina_ramo(r, home, conversas), encoding="utf-8")
        gerados.append(r["slug"])
    (RAIZ / f"{PAGINA_IA['slug']}.html").write_text(pagina_ia(), encoding="utf-8")
    (RAIZ / f"{PAGINA_TERESINA['slug']}.html").write_text(pagina_teresina(), encoding="utf-8")
    sem_arquivo = [f["arquivo"] for f in FICHAS for ext in ("pdf", "docx") if not (RAIZ / "fichas" / f"{f['arquivo']}.{ext}").exists()]
    if sem_arquivo:
        raise SystemExit(f"fichas sem PDF ou Word (rode ferramentas/fichas_anamnese.py): {sem_arquivo}")
    (RAIZ / f"{PAGINA_FICHA['slug']}.html").write_text(pagina_ficha(), encoding="utf-8")
    (RAIZ / f"{PAGINA_TUSS['slug']}.html").write_text(pagina_tuss(), encoding="utf-8")
    gerados += [PAGINA_IA["slug"], PAGINA_TERESINA["slug"], PAGINA_FICHA["slug"], PAGINA_TUSS["slug"]]
    (RAIZ / "sitemap.xml").write_text(sitemap(gerados), encoding="utf-8")
    (RAIZ / "llms.txt").write_text(llms_txt(), encoding="utf-8")
    print(f"{len(gerados)} páginas, sitemap.xml e llms.txt gerados")


if __name__ == "__main__":
    main()
