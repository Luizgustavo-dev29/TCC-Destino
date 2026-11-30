import sys
import os
import re
import html
import random
import pygame
import smtplib
from typing import Any
from io import BytesIO
from email.utils import make_msgid
from email.message import EmailMessage

import numpy as np
import matplotlib
matplotlib.use("Agg")  # Gera o gráfico sem abrir outra janela.
import matplotlib.pyplot as plt


# ----------------------------
# Configurações iniciais
# ----------------------------
pygame.init()

LARGURA, ALTURA = 800, 600
tela = pygame.display.set_mode((LARGURA, ALTURA))
pygame.display.set_caption("Destino")

# ----------------------------
# Imagens dos personagens
# ----------------------------
# Caminho baseado na pasta do script (e não na pasta de onde você roda o comando).
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TAM_PERSONAGEM = (230, 250)  # mesma área usada em tela_perguntas


def carregar_e_ajustar(caminho, tam_max):
    """Carrega a imagem e ajusta ao tamanho máximo mantendo a proporção, com suavização."""
    img = pygame.image.load(caminho).convert_alpha()
    larg, alt = img.get_size()
    escala = min(tam_max[0] / larg, tam_max[1] / alt)
    novo_tam = (max(1, int(larg * escala)), max(1, int(alt * escala)))
    return pygame.transform.smoothscale(img, novo_tam)


imagens_personagens = {}
for _nome, _arquivo in {
    "Marcelo": "Img/nerd.png",
    "Ângela": "Img/garota_confusa.png",
    "Anderson": "Img/garoto_popular.png",
    "Leonardo": "Img/lider_sala.png",
}.items():
    caminho = os.path.join(BASE_DIR, _arquivo)
    try:
        imagens_personagens[_nome] = carregar_e_ajustar(caminho, TAM_PERSONAGEM)
    except (pygame.error, FileNotFoundError) as e:
        # Sem a imagem, o jogo desenha um quadrado branco no lugar.
        print(f"[AVISO] Não carregou {_nome}: {caminho} -> {e}")

# Fontes e cores
fonte_titulo = pygame.font.SysFont("timesnewroman", 56, bold=True)
fonte_texto = pygame.font.SysFont("arial", 22)
fonte_pequena = pygame.font.SysFont("arial", 18)

BRANCO = (255, 255, 255)
PRETO = (10, 10, 10)
CINZA = (45, 45, 45)
AZUL = (80, 120, 220)
VERDE = (80, 200, 120)
AMARELO = (230, 200, 60)
VERMELHO = (220, 80, 80)

CLOCK = pygame.time.Clock()
FPS = 60

# ----------------------------
# Tipos de interesse (Tipologia de Holland - RIASEC)
# ----------------------------
# Cada opção escolhida soma pontos em UM dos seis tipos.
TIPOS = ["Realista", "Investigativo", "Artístico", "Social", "Empreendedor", "Convencional"]
LETRA_DO_TIPO = {
    "Realista": "R",
    "Investigativo": "I",
    "Artístico": "A",
    "Social": "S",
    "Empreendedor": "E",
    "Convencional": "C",
}
TIPO_DA_LETRA = {letra: tipo for tipo, letra in LETRA_DO_TIPO.items()}

NUM_RODADAS = 8            # perguntas por partida (o banco abaixo tem 16)
PONTOS_POR_ESCOLHA = 1     # pontos somados ao tipo da opção escolhida
MOSTRAR_BARRAS = True      # False = esconde o placar durante o jogo (evita que o jogador "mire" num perfil)

atributos = {tipo: 0 for tipo in TIPOS}   # pontuação atual de cada tipo
ATR_MIN, ATR_MAX = 0, NUM_RODADAS * PONTOS_POR_ESCOLHA
ORDEM_PRIMEIRA_ESCOLHA = {}               # rodada em que cada tipo foi escolhido pela 1ª vez (desempate)


def ajustar_atributos(delta, rodada=None):
    for k, v in delta.items():
        if k in atributos:
            atributos[k] = max(ATR_MIN, min(ATR_MAX, atributos[k] + v))
            if v > 0 and rodada is not None:
                ORDEM_PRIMEIRA_ESCOLHA.setdefault(k, rodada)


def opcao(texto, letra):
    """Opção de resposta: texto do botão + tipo RIASEC (R, I, A, S, E ou C) que ela pontua."""
    return (texto, {TIPO_DA_LETRA[letra]: PONTOS_POR_ESCOLHA})


# ----------------------------
# Perguntas (4 opções, cada uma de um tipo RIASEC diferente)
# ----------------------------
# Cada tipo aparece 10 ou 11 vezes entre as 64 opções do banco (balanceado).
perguntas = [
    # Marcelo
    {
        "personagem": "Marcelo",
        "fala": "Marcelo sugere criar um cronograma com prazos rígidos para o grupo.",
        "opcoes": [
            opcao("Aceitar e montar a planilha com todos os prazos", "C"),
            opcao("Medir quanto tempo cada etapa leva antes de fixar prazos", "I"),
            opcao("Propor um cronograma visual e colorido para o grupo", "A"),
            opcao("Construir um quadro físico de tarefas para a sala", "R"),
        ]
    },
    {
        "personagem": "Marcelo",
        "fala": "Ele percebe que alguns colegas não estão acompanhando o ritmo.",
        "opcoes": [
            opcao("Parar para explicar com calma", "S"),
            opcao("Descobrir em qual parte cada colega travou", "I"),
            opcao("Mostrar na prática, fazendo junto com eles", "R"),
            opcao("Redistribuir as tarefas para o grupo recuperar o ritmo", "E"),
        ]
    },
    {
        "personagem": "Marcelo",
        "fala": "O prazo está apertando. Quer assumir todas as tarefas para garantir.",
        "opcoes": [
            opcao("Listar as tarefas e dividir de forma igual", "C"),
            opcao("Assumir a coordenação e cobrar cada entrega", "E"),
            opcao("Arregaçar as mangas e executar a parte mais prática", "R"),
            opcao("Conversar para que ninguém fique sobrecarregado", "S"),
        ]
    },
    {
        "personagem": "Marcelo",
        "fala": "Na apresentação final, ele quer usar gráficos técnicos complicados.",
        "opcoes": [
            opcao("Manter os gráficos e explicar os dados com precisão", "I"),
            opcao("Redesenhar os gráficos de forma mais criativa", "A"),
            opcao("Simplificar para que todos entendam", "S"),
            opcao("Montar e testar o equipamento da apresentação", "R"),
        ]
    },

    # Ângela
    {
        "personagem": "Ângela",
        "fala": "Aparece com uma ideia criativa para o trabalho, mas é arriscada.",
        "opcoes": [
            opcao("Abraçar a ideia e ajudar a desenvolvê-la", "A"),
            opcao("Pesquisar se ideias parecidas já deram certo", "I"),
            opcao("Fazer um teste rápido com materiais simples", "R"),
            opcao("Listar os riscos e preparar um plano de reserva", "C"),
        ]
    },
    {
        "personagem": "Ângela",
        "fala": "Ela fica ansiosa porque ninguém entende seu conceito artístico.",
        "opcoes": [
            opcao("Escutar com atenção e acalmá-la", "S"),
            opcao("Criar um esboço que mostre o conceito dela", "A"),
            opcao("Pedir que explique a lógica por trás do conceito", "I"),
            opcao("Construir uma maquete para o grupo ver na prática", "R"),
        ]
    },
    {
        "personagem": "Ângela",
        "fala": "Na apresentação, ela se perde tentando explicar o projeto.",
        "opcoes": [
            opcao("Ajudar a explicar em palavras simples", "S"),
            opcao("Assumir a fala e conduzir a apresentação", "E"),
            opcao("Retomar o roteiro e organizar a ordem dos tópicos", "C"),
            opcao("Deixar ela improvisar do jeito dela", "A"),
        ]
    },
    {
        "personagem": "Ângela",
        "fala": "Faltam recursos para executar sua proposta.",
        "opcoes": [
            opcao("Improvisar com os materiais que houver", "R"),
            opcao("Voltar ao plano original, dentro do orçamento", "C"),
            opcao("Buscar apoio e patrocínio fora do grupo", "E"),
            opcao("Pesquisar alternativas mais baratas", "I"),
        ]
    },

    # Anderson
    {
        "personagem": "Anderson",
        "fala": "Se oferece para ser o porta-voz do grupo.",
        "opcoes": [
            opcao("Aceitar e representar o grupo com confiança", "E"),
            opcao("Sugerir revezar a fala para todos participarem", "S"),
            opcao("Preparar um roteiro com os pontos principais", "C"),
            opcao("Dar ideias criativas para a fala dele", "A"),
        ]
    },
    {
        "personagem": "Anderson",
        "fala": "Ele decide convidar outros colegas de fora para ajudar.",
        "opcoes": [
            opcao("Acolher os colegas e integrá-los ao grupo", "S"),
            opcao("Definir regras e papéis claros para quem chegar", "C"),
            opcao("Descobrir o que cada convidado sabe e pode contribuir", "I"),
            opcao("Colocar os convidados para ajudar na parte prática", "R"),
        ]
    },
    {
        "personagem": "Anderson",
        "fala": "Improvisa uma fala engraçada na apresentação.",
        "opcoes": [
            opcao("Entrar na brincadeira e improvisar também", "A"),
            opcao("Aproveitar o clima para prender a atenção da plateia", "E"),
            opcao("Conversar com ele depois sobre o que funcionou", "S"),
            opcao("Lembrar o grupo de voltar ao roteiro", "C"),
        ]
    },
    {
        "personagem": "Anderson",
        "fala": "Após o trabalho, recebe aplausos, mas esquece de citar os outros.",
        "opcoes": [
            opcao("Subir ao palco e destacar o trabalho do grupo", "E"),
            opcao("Conversar com ele depois, com cuidado", "S"),
            opcao("Registrar por escrito quem fez cada parte", "C"),
            opcao("Refletir sobre o que fez o projeto dar certo", "I"),
        ]
    },

    # Leonardo
    {
        "personagem": "Leonardo",
        "fala": "Um colega sugere uma solução arriscada e criativa.",
        "opcoes": [
            opcao("Apoiar e acrescentar algo original à ideia", "A"),
            opcao("Analisar prós e contras antes de decidir", "I"),
            opcao("Montar um teste rápido para ver se funciona", "R"),
            opcao("Assumir o risco e liderar a execução", "E"),
        ]
    },
    {
        "personagem": "Leonardo",
        "fala": "O grupo começa a brigar sobre quem faz o quê.",
        "opcoes": [
            opcao("Montar uma tabela de tarefas e responsáveis", "C"),
            opcao("Ouvir cada um e mediar o conflito", "S"),
            opcao("Decidir e assumir a liderança do grupo", "E"),
            opcao("Começar a executar a parte prática para destravar", "R"),
        ]
    },
    {
        "personagem": "Leonardo",
        "fala": "Um membro do grupo está desmotivado e sem ânimo.",
        "opcoes": [
            opcao("Conversar e animar o colega", "S"),
            opcao("Propor uma atividade diferente e criativa", "A"),
            opcao("Definir uma meta empolgante para o grupo", "E"),
            opcao("Descobrir o que está causando o desânimo", "I"),
        ]
    },
    {
        "personagem": "Leonardo",
        "fala": "Na apresentação, sugere seguir o plano seguro em vez de improvisar.",
        "opcoes": [
            opcao("Concordar e seguir o plano ensaiado", "C"),
            opcao("Improvisar de forma criativa", "A"),
            opcao("Testar todo o equipamento antes de começar", "R"),
            opcao("Estudar as possíveis perguntas e preparar respostas", "I"),
        ]
    }
]

areas = {
    "Realista": {
        "descricao": "Gosta de atividades práticas: construir, consertar, operar equipamentos e trabalhar com coisas concretas.",
        "cursos": "Engenharia Civil, Engenharia Mecânica, Agronomia, Educação Física, Ciências Aeronáuticas",
        "explorar": "oficinas, projetos de robótica ou eletrônica, hortas, marcenaria e outras atividades de montar e consertar coisas."
    },
    "Investigativo": {
        "descricao": "Gosta de observar, analisar e pesquisar, entendendo como as coisas funcionam e resolvendo problemas com lógica.",
        "cursos": "Ciência da Computação, Biomedicina, Física, Matemática, Química",
        "explorar": "feiras de ciências, desafios de lógica, programação, leituras de divulgação científica e pequenos projetos de pesquisa."
    },
    "Artístico": {
        "descricao": "Gosta de criar e se expressar de forma original, valorizando liberdade, estética e novas ideias.",
        "cursos": "Design, Arquitetura e Urbanismo, Publicidade e Propaganda, Artes Visuais, Audiovisual",
        "explorar": "desenho, música, escrita, fotografia, vídeo ou design, guardando suas ideias em um portfólio."
    },
    "Social": {
        "descricao": "Gosta de ajudar, ensinar e ouvir as pessoas, e se realiza trabalhando em cooperação.",
        "cursos": "Psicologia, Pedagogia, Enfermagem, Serviço Social, Fisioterapia",
        "explorar": "voluntariado, monitorias e projetos comunitários, praticando escuta ativa nos trabalhos em grupo."
    },
    "Empreendedor": {
        "descricao": "Gosta de liderar, persuadir e negociar, tomando iniciativa e assumindo riscos para alcançar objetivos.",
        "cursos": "Administração, Direito, Marketing, Relações Internacionais, Comércio Exterior",
        "explorar": "organizar eventos e projetos, grêmios, debates e competições de negócios, praticando apresentar suas ideias."
    },
    "Convencional": {
        "descricao": "Gosta de organização, regras claras e planejamento, cuidando de detalhes, dados e prazos com precisão.",
        "cursos": "Ciências Contábeis, Gestão Financeira, Logística, Gestão Pública, Secretariado Executivo",
        "explorar": "planilhas, agendas e controle de projetos, assumindo funções de planejamento nos trabalhos em grupo."
    }
}


def ranking_tipos():
    """Tipos do mais pontuado para o menos pontuado.
    Desempate: vence o tipo escolhido primeiro no jogo; depois, a ordem R-I-A-S-E-C."""
    return sorted(
        TIPOS,
        key=lambda t: (-atributos[t], ORDEM_PRIMEIRA_ESCOLHA.get(t, 999), TIPOS.index(t))
    )


def codigo_holland():
    """Código de três letras (ex.: 'ISA') com os três tipos mais pontuados."""
    return "".join(LETRA_DO_TIPO[t] for t in ranking_tipos()[:3])


def determinar_area():
    """Retorna (tipo_principal, info_do_tipo) pelo tipo mais pontuado."""
    principal = ranking_tipos()[0]
    return principal, areas[principal]


def sortear_perguntas(banco, quantidade):
    """Sorteia as perguntas da partida deixando cada tipo aparecer quase o mesmo número de vezes
    entre as opções (assim nenhum tipo leva vantagem só por aparecer mais)."""
    quantidade = min(quantidade, len(banco))
    melhor, melhor_dif = None, 0
    for _tentativa in range(3000):
        amostra = random.sample(banco, quantidade)
        aparicoes = {tipo: 0 for tipo in TIPOS}
        for bloco in amostra:
            for _texto, delta in bloco["opcoes"]:
                for tipo in delta:
                    aparicoes[tipo] += 1
        dif = max(aparicoes.values()) - min(aparicoes.values())
        if melhor is None or dif < melhor_dif:
            melhor, melhor_dif = amostra, dif
            if dif <= 1:
                break
    return melhor


# ----------------------------
# Utilitários de UI
# ----------------------------
def render_centered(text, font, y, color=BRANCO):
    surf = font.render(text, True, color)
    tela.blit(surf, (LARGURA // 2 - surf.get_width() // 2, y))


def desenhar_intro_fade():
    titulo = fonte_titulo.render("BEM-VINDO", True, BRANCO)
    titulo_rect = titulo.get_rect(center=(LARGURA // 2, 110))

    linhas = [
        "Pressione ENTER para começar."
    ]

    tela.fill(PRETO)
    tela.blit(titulo, titulo_rect)
    pygame.display.flip()

    for i, linha in enumerate(linhas):
        texto_surface = fonte_texto.render(linha, True, BRANCO).convert_alpha()
        texto_rect = texto_surface.get_rect(center=(LARGURA // 2, 260 + i * 40))
        start = pygame.time.get_ticks()
        dur = 1500  # ms
        while True:
            elapsed = pygame.time.get_ticks() - start
            alpha = min(255, int((elapsed / dur) * 255))
            texto_surface.set_alpha(alpha)
            tela.fill(PRETO)
            tela.blit(titulo, titulo_rect)
            tela.blit(texto_surface, texto_rect)
            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
            pygame.display.flip()
            CLOCK.tick(FPS)
            if alpha >= 255:
                break


_CACHE_FONTES = {}


def fonte_arial(tamanho):
    """Fonte Arial em cache (evita recriar a fonte a cada quadro)."""
    if tamanho not in _CACHE_FONTES:
        _CACHE_FONTES[tamanho] = pygame.font.SysFont("arial", tamanho)
    return _CACHE_FONTES[tamanho]


def desenhar_botao(rect, texto, hover):
    color = AZUL if hover else BRANCO
    pygame.draw.rect(tela, color, rect, border_radius=10)

    # Usa o maior tamanho de fonte em que o texto cabe em até 2 linhas.
    largura_util = rect.width - 20
    for tamanho in (22, 18, 16, 14):
        fonte_ajustada = fonte_arial(tamanho)
        linhas = wrap_text(texto, fonte_ajustada, largura_util)
        altura = len(linhas) * fonte_ajustada.get_linesize()
        if len(linhas) <= 2 and altura <= rect.height - 6:
            break

    y = rect.centery - altura // 2
    for linha in linhas:
        txt = fonte_ajustada.render(linha, True, PRETO)
        tela.blit(txt, (rect.centerx - txt.get_width() // 2, y))
        y += fonte_ajustada.get_linesize()


def desenhar_atributos():
    """Barras dos seis tipos RIASEC no topo (2 colunas x 3 linhas)."""
    y0 = 8
    largura_bar = 200
    espaco_horizontal = 50
    espaco_vertical = 46

    for i, tipo in enumerate(TIPOS):
        valor = atributos[tipo]
        linha = i // 2
        coluna = i % 2
        x = 50 + coluna * (largura_bar + espaco_horizontal)
        y = y0 + linha * espaco_vertical

        txt = fonte_pequena.render(f"{LETRA_DO_TIPO[tipo]} · {tipo}", True, BRANCO)
        tela.blit(txt, (x, y))
        pygame.draw.rect(tela, CINZA, (x, y + 22, largura_bar, 14), border_radius=8)
        fill_w = int((valor / ATR_MAX) * largura_bar)
        pygame.draw.rect(tela, VERDE, (x, y + 22, fill_w, 14), border_radius=8)


def wrap_text(text, font, max_width):
    words = text.split(' ')
    lines = []
    cur = ""
    for w in words:
        test = cur + (" " if cur else "") + w
        if font.size(test)[0] <= max_width:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


# ----------------------------
# Tela de perguntas
# ----------------------------
def tela_perguntas(sequencia):
    respostas = []
    for idx, bloco in enumerate(sequencia):
        personagem = bloco["personagem"]
        fala = bloco["fala"]
        # A posição das opções muda a cada partida (evita viés de posição).
        opcoes = random.sample(bloco["opcoes"], len(bloco["opcoes"]))

        rodando = True
        quadro = pygame.Rect(30, 160, LARGURA - 60, 420)
        area_personagem = pygame.Rect(quadro.left + 30, quadro.top + 40, 230, 250)

        # Botões em grade 2x2 na parte de baixo do quadro (cabem até 4 opções).
        botao_w, botao_h, folga_x, folga_y = 330, 50, 20, 12
        grade_x = quadro.centerx - (2 * botao_w + folga_x) // 2
        grade_y = quadro.bottom - 8 - (2 * botao_h + folga_y)
        botoes = [
            pygame.Rect(grade_x + (i % 2) * (botao_w + folga_x),
                        grade_y + (i // 2) * (botao_h + folga_y),
                        botao_w, botao_h)
            for i in range(len(opcoes))
        ]

        # Área da fala: à direita da imagem do personagem.
        fala_x0 = area_personagem.right + 40
        area_fala_largura = quadro.right - 30 - fala_x0

        while rodando:
            tela.fill(PRETO)
            if MOSTRAR_BARRAS:
                desenhar_atributos()

            img = imagens_personagens.get(personagem)
            if img:
                # Imagem já foi redimensionada (com suavização) ao carregar.
                pos = img.get_rect(center=area_personagem.center)
                tela.blit(img, pos)
            else:
                pygame.draw.rect(tela, BRANCO, area_personagem, border_radius=12)

            nome_surf = fonte_texto.render(personagem, True, BRANCO)
            tela.blit(nome_surf, (area_personagem.left + 6, area_personagem.top - 28))

            fonte_fala = fonte_texto
            fala_lines = wrap_text(fala, fonte_fala, area_fala_largura)
            if len(fala_lines) > 4:
                fonte_fala = fonte_arial(20)
                fala_lines = wrap_text(fala, fonte_fala, area_fala_largura)

            total_altura = sum([fonte_fala.size(l)[1] + 6 for l in fala_lines])
            y_text = area_personagem.centery - total_altura // 2

            for line in fala_lines:
                txt_s = fonte_fala.render(line, True, BRANCO)
                rect = txt_s.get_rect(midtop=(fala_x0 + area_fala_largura // 2, y_text))
                tela.blit(txt_s, rect)
                y_text += txt_s.get_height() + 6

            mouse = pygame.mouse.get_pos()
            for rect_botao, (texto, _delta) in zip(botoes, opcoes):
                desenhar_botao(rect_botao, texto, rect_botao.collidepoint(mouse))

            indice_txt = fonte_pequena.render(f"Pergunta {idx + 1} / {len(sequencia)}", True, BRANCO)
            tela.blit(indice_txt, (quadro.right - indice_txt.get_width() - 12, quadro.top + 8))

            for ev in pygame.event.get():
                if ev.type == pygame.QUIT:
                    pygame.quit()
                    sys.exit()
                if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and rodando:
                    escolha = None
                    for i, rect_botao in enumerate(botoes):
                        if rect_botao.collidepoint(ev.pos):
                            escolha = i
                            break
                    if escolha is not None:
                        delta = opcoes[escolha][1]
                        ajustar_atributos(delta, rodada=idx + 1)
                        respostas.append((idx + 1, delta))
                        rodando = False

            pygame.display.flip()
            CLOCK.tick(FPS)
    return respostas


# ----------------------------
# Tela final: resultado + nome e e-mail
# ----------------------------
class TextBox:
    def __init__(self, x, y, w, h, placeholder=""):
        self.rect = pygame.Rect(x, y, w, h)
        self.text = ""
        self.placeholder = placeholder
        self.active = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_RETURN:
                self.active = False
            elif event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.unicode and event.unicode.isprintable() and len(self.text) < 60:
                self.text += event.unicode

    def draw(self, screen):
        cor = AZUL if self.active else BRANCO
        pygame.draw.rect(screen, cor, self.rect, 2, border_radius=6)
        if self.text:
            surf = fonte_texto.render(self.text, True, BRANCO)
        else:
            surf = fonte_texto.render(self.placeholder, True, (150, 150, 150))
        screen.blit(surf, (self.rect.x + 8, self.rect.y + 8))


def email_valido(email):
    return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) is not None


def tela_resultado():
    ranking = ranking_tipos()
    codigo = codigo_holland()
    info = areas[ranking[0]]
    menos = ", ".join(tipos_menos_escolhidos())

    nome_box = TextBox(200, 390, 400, 40, "Digite seu nome")
    email_box = TextBox(200, 440, 400, 40, "Digite seu e-mail")
    botao = pygame.Rect(330, 500, 140, 45)
    erro = ""
    titulo_font = pygame.font.SysFont("timesnewroman", 34, bold=True)

    while True:
        tela.fill(PRETO)
        quadro = pygame.Rect(40, 60, LARGURA - 80, 510)
        pygame.draw.rect(tela, CINZA, quadro, border_radius=16)

        titulo = titulo_font.render(f"Seu código Holland: {codigo}", True, BRANCO)
        tela.blit(titulo, (LARGURA // 2 - titulo.get_width() // 2, 78))
        sub = fonte_texto.render(" · ".join(ranking[:3]), True, AMARELO)
        tela.blit(sub, (LARGURA // 2 - sub.get_width() // 2, 126))

        y = 166
        for line in wrap_text(info["descricao"], fonte_texto, 650):
            tela.blit(fonte_texto.render(line, True, BRANCO), (75, y))
            y += 28
        y += 4
        for line in wrap_text("Cursos para explorar: " + info["cursos"], fonte_pequena, 650):
            tela.blit(fonte_pequena.render(line, True, AMARELO), (75, y))
            y += 24
        y += 6
        for line in wrap_text(f"Menos escolhido(s) nesta partida: {menos}", fonte_pequena, 650):
            tela.blit(fonte_pequena.render(line, True, BRANCO), (75, y))
            y += 24
        tela.blit(fonte_pequena.render(
            "Digite seu nome e e-mail para receber o relatório completo:", True, BRANCO), (75, 360))

        nome_box.draw(tela)
        email_box.draw(tela)

        mouse = pygame.mouse.get_pos()
        pygame.draw.rect(tela, (100, 255, 100) if botao.collidepoint(mouse) else VERDE, botao, border_radius=10)
        txt = fonte_texto.render("Enviar", True, PRETO)
        tela.blit(txt, (botao.centerx - txt.get_width() // 2, botao.centery - txt.get_height() // 2))

        if erro:
            e = fonte_pequena.render(erro, True, VERMELHO)
            tela.blit(e, (LARGURA // 2 - e.get_width() // 2, 552))

        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            nome_box.handle_event(ev)
            email_box.handle_event(ev)
            if ev.type == pygame.MOUSEBUTTONDOWN and ev.button == 1 and botao.collidepoint(ev.pos):
                nome = nome_box.text.strip()
                email = email_box.text.strip()
                if not nome or not email:
                    erro = "Preencha o nome e o e-mail."
                elif not email_valido(email):
                    erro = "O e-mail informado não parece válido."
                else:
                    return nome, email

        pygame.display.flip()
        CLOCK.tick(FPS)


def tela_mensagem(linhas, cor=BRANCO, esperar_clique=False):
    """Mostra uma mensagem central. Se esperar_clique, aguarda tecla/clique."""
    while True:
        tela.fill(PRETO)
        y = ALTURA // 2 - 20 * len(linhas)
        for linha in linhas:
            render_centered(linha, fonte_texto, y, cor)
            y += 40
        if esperar_clique:
            render_centered("Clique ou pressione uma tecla para sair.", fonte_pequena, ALTURA - 60, BRANCO)
        pygame.display.flip()
        CLOCK.tick(FPS)
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if esperar_clique and ev.type in (pygame.KEYDOWN, pygame.MOUSEBUTTONDOWN):
                return
        if not esperar_clique:
            return


# ---------------------------------------------------------
# Relatório de desempenho e envio por e-mail
# ---------------------------------------------------------
def classificar_pontuacao(valor):
    """Classifica quantas das rodadas escolheram este tipo."""
    proporcao = valor / ATR_MAX if ATR_MAX else 0
    if proporcao >= 0.4:
        return "Interesse predominante"
    if proporcao >= 0.2:
        return "Interesse moderado"
    if valor > 0:
        return "Interesse ocasional"
    return "Não escolhido nesta partida"


def tipos_menos_escolhidos():
    """Tipos com a menor pontuação (podem ser vários, em caso de empate)."""
    menor = min(atributos.values())
    return [t for t in TIPOS if atributos[t] == menor]


def criar_grafico_hexagono(nome_jogador):
    """Gera em memória um gráfico radar em formato de hexágono (PNG) com os seis tipos RIASEC."""
    nomes = list(TIPOS)
    valores = [atributos[n] for n in nomes]
    n = len(nomes)

    angulos = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angulos_fech = angulos + angulos[:1]
    valores_fech = valores + valores[:1]

    fig, ax = plt.subplots(figsize=(7.5, 7.5), subplot_kw=dict(polar=True))
    ax: Any
    ax.set_theta_offset(np.pi / 2)      # primeiro eixo no topo
    ax.set_theta_direction(-1)          # sentido horário
    ax.set_ylim(0, ATR_MAX)
    ax.set_yticks([])
    ax.grid(False)
    ax.spines["polar"].set_visible(False)

    # Grade em formato de hexágono (4 níveis até o máximo de pontos)
    passo = max(1, ATR_MAX // 4)
    for nivel in range(passo, ATR_MAX + 1, passo):
        ax.plot(angulos_fech, [nivel] * (n + 1), color="#BBBBBB", linewidth=0.9, zorder=1)
        ax.text(angulos[0], nivel + ATR_MAX * 0.02, str(nivel), ha="center", va="bottom",
                fontsize=8, color="#777777")
    # Eixos
    for a in angulos:
        ax.plot([a, a], [0, ATR_MAX], color="#CCCCCC", linewidth=0.9, zorder=1)

    # Área do jogador
    ax.fill(angulos_fech, valores_fech, color="#4F78DC", alpha=0.35, zorder=2)
    ax.plot(angulos_fech, valores_fech, color="#2A4DB0", linewidth=2.5,
            marker="o", markersize=7, zorder=3)

    # A pontuação vai dentro do rótulo, abaixo do nome, para nunca sobrepor o texto.
    rotulos = [f"{LETRA_DO_TIPO[nome]} - {nome}\n{v}/{ATR_MAX}" for nome, v in zip(nomes, valores)]
    ax.set_xticks(angulos)
    ax.set_xticklabels(rotulos, fontsize=12, fontweight="bold")
    ax.tick_params(axis="x", pad=18)

    ax.set_title(f"Interesses de {nome_jogador} (código {codigo_holland()})\nJogo Destino",
                 fontsize=14, pad=35)

    fig.tight_layout()
    imagem = BytesIO()
    fig.savefig(imagem, format="png", dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    imagem.seek(0)
    return imagem


def montar_relatorio(nome_jogador):
    """Texto simples do relatório."""
    ranking = ranking_tipos()
    codigo = codigo_holland()
    principal, info_principal = determinar_area()

    linhas = [
        f"Olá, {nome_jogador}!",
        "",
        "Este é o seu relatório de interesses no jogo Destino.",
        "O gráfico em hexágono está anexado a este e-mail.",
        "",
        f"SEU CÓDIGO HOLLAND: {codigo} ({', '.join(ranking[:3])})",
        f"Tipo predominante: {principal}",
        info_principal["descricao"],
        "",
        "CURSOS PARA EXPLORAR"
    ]
    for tipo in ranking[:3]:
        linhas.append(f"{tipo}: {areas[tipo]['cursos']}")

    linhas.extend([
        "",
        f"Tipos menos escolhidos nesta partida (vale conhecer também): {', '.join(tipos_menos_escolhidos())}",
        "",
        "ANÁLISE DOS SEIS TIPOS"
    ])

    for tipo in ranking:
        valor = atributos[tipo]
        info = areas[tipo]
        linhas.extend([
            "",
            f"{tipo} ({LETRA_DO_TIPO[tipo]}): {valor}/{ATR_MAX} - {classificar_pontuacao(valor)}",
            info["descricao"],
            f"Para explorar: {info['explorar']}"
        ])

    linhas.extend([
        "",
        "Lembre-se: este resultado representa suas escolhas durante esta partida. "
        "Ele não é um diagnóstico, nem define suas capacidades ou seu futuro. "
        "Interesses podem mudar ao longo da vida.",
        "Use as sugestões como ideias para experimentar e conhecer áreas diferentes.",
        "",
        "Obrigado por jogar Destino!"
    ])
    return "\n".join(linhas)


def montar_relatorio_html(nome_jogador, cid):
    """Versão HTML do relatório, com o gráfico embutido no corpo do e-mail."""
    e = html.escape
    ranking = ranking_tipos()
    codigo = codigo_holland()
    principal, info_principal = determinar_area()

    cursos = "".join(
        f"<li><b>{e(t)}:</b> {e(areas[t]['cursos'])}</li>" for t in ranking[:3]
    )

    blocos = []
    for tipo in ranking:
        valor = atributos[tipo]
        info = areas[tipo]
        blocos.append(
            f"<h3 style='margin-bottom:2px'>{e(tipo)} ({LETRA_DO_TIPO[tipo]}): {valor}/{ATR_MAX} "
            f"<span style='font-weight:normal;color:#555'>- {e(classificar_pontuacao(valor))}</span></h3>"
            f"<p style='margin-top:2px'>{e(info['descricao'])}<br>"
            f"<b>Para explorar:</b> {e(info['explorar'])}</p>"
        )

    return f"""\
<html><body style="font-family:Arial,sans-serif;max-width:640px;margin:auto;color:#222">
<h2>Olá, {e(nome_jogador)}!</h2>
<p>Este é o seu relatório de interesses no jogo <b>Destino</b>.</p>
<p style="text-align:center"><img src="cid:{cid}" alt="Gráfico em hexágono" style="max-width:100%"></p>
<h3>Seu código Holland: {e(codigo)} ({e(', '.join(ranking[:3]))})</h3>
<p><b>Tipo predominante: {e(principal)}</b><br>{e(info_principal['descricao'])}</p>
<p><b>Cursos para explorar</b></p>
<ul>{cursos}</ul>
<p><b>Tipos menos escolhidos nesta partida</b> (vale conhecer também): {e(', '.join(tipos_menos_escolhidos()))}</p>
<hr>
<h2>Análise dos seis tipos</h2>
{''.join(blocos)}
<hr>
<p style="color:#555;font-size:13px">Este resultado representa suas escolhas durante esta partida.
Ele não é um diagnóstico, nem define suas capacidades ou seu futuro.
Interesses podem mudar ao longo da vida. Use as sugestões como ideias para experimentar e conhecer áreas diferentes.</p>
<p>Obrigado por jogar Destino!</p>
</body></html>"""


def enviar_relatorio_email(nome_jogador, email_destino):
    """
    Envia o relatório e o gráfico em hexágono por SMTP.
    Configure as variáveis de ambiente:
      DESTINO_EMAIL_REMETENTE  (ex.: seuemail@gmail.com)
      DESTINO_EMAIL_SENHA      (no Gmail, use uma "senha de app")
    """
    remetente = os.getenv("DESTINO_EMAIL_REMETENTE")
    senha = os.getenv("DESTINO_EMAIL_SENHA")

    if not remetente or not senha:
        raise RuntimeError(
            "Configure DESTINO_EMAIL_REMETENTE e DESTINO_EMAIL_SENHA "
            "nas variáveis de ambiente antes de enviar."
        )
    if not email_valido(email_destino):
        raise ValueError("O endereço de e-mail informado não é válido.")

    grafico_bytes = criar_grafico_hexagono(nome_jogador).getvalue()
    cid = make_msgid(domain="destino.local")  # formato <...@destino.local>

    mensagem = EmailMessage()
    mensagem["Subject"] = "Seu resultado no jogo Destino"
    mensagem["From"] = remetente
    mensagem["To"] = email_destino
    mensagem.set_content(montar_relatorio(nome_jogador))
    mensagem.add_alternative(montar_relatorio_html(nome_jogador, cid[1:-1]), subtype="html")

    # Gráfico dentro do corpo HTML
    corpo_html = mensagem.get_body(preferencelist=("html",))
    if corpo_html is not None:
        corpo_html.add_related(
        grafico_bytes, maintype="image", subtype="png", cid=cid
        )
    # Gráfico também como anexo
    mensagem.add_attachment(
        grafico_bytes,
        maintype="image",
        subtype="png",
        filename="grafico_hexagono_destino.png"
    )

    # Configuração para Gmail. Para outro provedor, ajuste servidor e porta.
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as servidor:
        servidor.login(remetente, senha)
        servidor.send_message(mensagem)


# ----------------------------
# Execução principal
# ----------------------------
def main():
    desenhar_intro_fade()

    esperando = True
    while esperando:
        for ev in pygame.event.get():
            if ev.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if ev.type == pygame.KEYDOWN and ev.key == pygame.K_RETURN:
                esperando = False
        CLOCK.tick(FPS)

    registros = tela_perguntas(sortear_perguntas(perguntas, NUM_RODADAS))

    # Ao terminar, o jogador escreve nome e e-mail.
    nome, email = tela_resultado()

    # Envia o relatório com o gráfico em hexágono.
    tela_mensagem(["Enviando seu relatório...", "Aguarde um instante."])
    try:
        enviar_relatorio_email(nome, email)
        print(f"Relatório enviado com sucesso para {email}.")
        tela_mensagem(["Relatório enviado!", f"Confira a caixa de entrada de {email}.",
                       "(Veja também a pasta de spam.)"], VERDE, esperar_clique=True)
    except Exception as erro:
        print(f"Não foi possível enviar o relatório: {erro}")
        tela_mensagem(["Não foi possível enviar o e-mail.",
                       "Confira a conexão e as configurações de e-mail."], VERMELHO,
                      esperar_clique=True)

    pygame.quit()

    return {
        "nome": nome,
        "email": email,
        "regi": registros,
        "atributos": atributos.copy(),
        "codigo": codigo_holland()
    }


if __name__ == "__main__":
    main()
