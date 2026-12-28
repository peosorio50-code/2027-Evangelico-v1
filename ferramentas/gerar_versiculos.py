#!/usr/bin/env python3
"""Gera prototipo/versiculos.js a partir da Bíblia Livre (CC BY 3.0 BR).

Uso: python3 ferramentas/gerar_versiculos.py PorBLivre.json
O arquivo vem de github.com/scrollmapper/bible_databases (formats/json/PorBLivre.json).

A IA escolhe o número de um versículo deste banco. Ela nunca escreve o texto bíblico.
CORTES tira os títulos dos salmos e reduz trechos longos; ERROS corrige falhas de digitação
do arquivo de origem. Qualquer versículo novo passa por aqui e pela revisão pastoral.
"""
import json, pathlib, sys

LIVROS = {"Gn": 0, "Ex": 1, "Nm": 3, "Dt": 4, "Js": 5, "1Sm": 8, "1Rs": 10, "Ne": 15, "Sl": 18, "Pv": 19, "Is": 22, "Lm": 24, "Dn": 26, "Mq": 32, "Hc": 34,
          "Mt": 39, "Mc": 40, "Lc": 41, "Jo": 42, "At": 43, "Rm": 44, "1Co": 45, "2Co": 46, "Gl": 47, "Ef": 48, "Fp": 49,
          "Cl": 50, "1Ts": 51, "1Tm": 53, "2Tm": 54, "Hb": 57, "Tg": 58, "1Pe": 59, "1Jo": 61, "Ap": 65}
NOMES = {"Gn": "Gênesis", "Ex": "Êxodo", "Nm": "Números", "Dt": "Deuteronômio", "Js": "Josué", "1Sm": "1 Samuel", "1Rs": "1 Reis", "Ne": "Neemias", "Dn": "Daniel", "At": "Atos", "1Tm": "1 Timóteo", "Sl": "Salmo", "Pv": "Provérbios",
         "Is": "Isaías", "Lm": "Lamentações", "Mq": "Miqueias", "Hc": "Habacuque", "Mt": "Mateus", "Mc": "Marcos", "Lc": "Lucas",
         "Jo": "João", "Rm": "Romanos", "1Co": "1 Coríntios", "2Co": "2 Coríntios", "Gl": "Gálatas", "Ef": "Efésios",
         "Fp": "Filipenses", "Cl": "Colossenses", "1Ts": "1 Tessalonicenses", "2Tm": "2 Timóteo", "Hb": "Hebreus",
         "Tg": "Tiago", "1Pe": "1 Pedro", "1Jo": "1 João", "Ap": "Apocalipse"}

# referência | temas. Sem tema: só para as manhãs prontas, a IA não recebe
LISTA = """
Lm 3:22-23 | recomeço, manhã, gratidão, culpa
Sl 90:12 | ano novo, tempo, decisão, propósito
Sl 121:1-2 | medo, viagem, proteção, ajuda
Sl 34:18 | tristeza, luto, coração partido
Sl 56:3 | medo, ansiedade
Sl 4:8 | insônia, noite, ansiedade, medo
Sl 46:1 | doença, angústia, hospital, crise na família
Sl 46:10 | agitação, controle, ansiedade, espera
Sl 23:4 | medo, doença, luto
Sl 27:14 | espera, demora, coragem
Sl 37:5 | decisão, planos, trabalho
Sl 37:7 | espera, inveja, injustiça, raiva
Sl 103:2 | gratidão, memória, alegria
Sl 118:24 | alegria, gratidão, manhã
Sl 127:1 | casa, família, trabalho, excesso de esforço
Sl 127:3 | filhos, gravidez, nascimento, gratidão
Sl 130:5 | espera, demora, silêncio
Sl 139:23-24 | autoexame, culpa, confusão
Sl 143:8 | manhã, decisão, direção
Sl 51:10 | culpa, arrependimento, recomeço
Sl 32:8 | decisão, direção, dúvida
Sl 42:11 | tristeza, desânimo, abatimento
Sl 55:22 | preocupação, peso, ansiedade
Sl 63:1 | sede de Deus, distância, secura, manhã
Sl 68:19 | cansaço, peso, dia a dia
Sl 73:26 | fraqueza, doença, limite, idade
Sl 94:19 | ansiedade, preocupação, pensamentos
Sl 119:105 | direção, estudo, dúvida
Sl 5:3 | manhã, oração, espera
Pv 3:5-6 | decisão, confiança, direção
Pv 16:3 | trabalho, planos, projeto
Pv 16:9 | planos, mudança de rumo, ano novo
Pv 15:1 | briga, conversa difícil, raiva
Is 26:3 | paz, ansiedade, prova, entrevista
Is 40:31 | cansaço, espera, desânimo
Is 41:10 | medo, doença, solidão, coragem
Is 43:18-19 | recomeço, passado, ano novo
Is 49:15 | solidão, abandono, rejeição
Lm 3:25-26 | espera, silêncio, paciência
Hc 3:17-18 | perda, falta de dinheiro, desemprego, fé na dificuldade
Mt 6:34 | dinheiro, ansiedade, futuro, contas
Mt 11:28-29 | cansaço, sobrecarga, cuidar de todos
Mt 7:7 | oração, pedido, perseverança
Mc 1:35 | manhã, oração, rotina, falta de tempo
Mc 9:24 | dúvida, fé fraca, incredulidade, raiva de Deus
Jo 14:27 | paz, medo, ansiedade
Jo 16:33 | aflição, coragem, notícias ruins
Jo 11:25 | luto, morte, esperança
Jo 11:35 | luto, saudade, choro
Rm 8:26 | sem palavras, oração, fraqueza
Rm 12:12 | espera, aflição, perseverança
Rm 12:15 | alegria de outra pessoa, luto de outra pessoa, amizade
Rm 12:18 | conflito, família, vizinhos, paz
1Co 13:4-5 | casamento, amor, paciência, família
2Co 12:9 | fraqueza, limite, doença
2Co 1:3-4 | consolo, luto, ajudar outra pessoa
Gl 6:9 | cansaço de fazer o bem, desânimo, serviço, cuidado de idosos
Ef 4:2-3 | casamento, convivência, paciência, igreja
Ef 4:26 | raiva, briga
Ef 4:32 | perdão, mágoa, família
Fp 4:6-7 | ansiedade, entrevista, exame, preocupação
Fp 3:13-14 | recomeço, passado, ano novo, metas
Cl 3:13 | perdão, casamento, mágoa
Cl 3:15 | paz, gratidão, conflito
Cl 3:23 | trabalho, estudo, rotina, trabalho de casa
1Ts 5:16-18 | gratidão, alegria, oração
2Tm 1:7 | medo, timidez, coragem
Hb 4:16 | culpa, vergonha, pedido de ajuda
Hb 10:24-25 | igreja, afastamento, solidão, amizade
Tg 1:5 | decisão, sabedoria, dúvida
Tg 1:19 | raiva, conversa difícil, filhos
1Pe 5:7 | ansiedade, peso, preocupação
1Jo 1:9 | culpa, pecado, arrependimento
Js 24:15 | família, casa, ano novo, compromisso
Js 1:9 | medo, mudança, começo, trabalho novo
Nm 6:24-26 | filhos, bênção, família, despedida
Ap 21:4 | luto, dor, esperança
Dt 31:8 | medo, mudança, solidão, futuro
Lc 11:1 |
Mt 6:6 |
Mt 6:9 |
Mt 6:10 |
Mt 6:11 |
Mt 6:12 |
Mt 6:13 |
Mt 14:30 |
1Sm 1:15 |
Lc 18:13 |
Ne 2:4 |
Mc 10:51 |
1Rs 3:9 |
Lc 22:42 |
Sl 13:1 |
Dn 6:10 |
Lc 18:1 |
Sl 131:2 |
1Tm 2:1 |
Cl 1:9 |
Fp 1:3-4 |
Tg 5:16 |
Mt 5:44 |
At 12:5 |
Sl 116:1-2 |
"""
CORTES = {"Sl 121:1-2": ("Cântico dos degraus: ", ""), "Sl 46:1": ("Cântico sobre “Alamote”; para o regente, dos filhos de Coré: ", ""),
          "Sl 127:1": ("Cântico dos degraus, de Salomão: ", ""), "Sl 63:1": ("Salmo de Davi, quando ele estava no deserto de Judá: ", ""),
          "Sl 119:105": ("Nun:", ""), "Sl 68:19": (" (Selá)", ""),
          "Sl 13:1": ("Salmo de Davi, para o regente: ", ""), "Ne 2:4": ("Deus dos céus,", "Deus dos céus.")}
TRECHOS = {"Js 24:15": "eu e minha casa serviremos ao SENHOR.",
           "Fp 3:13-14": "uma coisa faço: esqueço as coisas que ficam para trás, e avanço para as que estão adiante",
           "Lc 11:1": "Senhor, ensina-nos a orar", "Mt 6:6": "quando orares, entra em teu quarto, fecha tua porta, e ora a teu Pai, que está em segredo",
           "Mt 6:9": "Pai nosso, que estás nos céus, santificado seja o teu nome.", "1Sm 1:15": "tenho derramado minha alma diante do SENHOR.",
           "Lc 18:13": "Ó Deus, tem misericórdia de mim, que sou pecador.", "1Rs 3:9": "Dá, pois a teu servo coração dócil para julgar a teu povo, para discernir entre o bom e o mau",
           "Lc 22:42": "Pai, se tu quiseres, passa este copo de mim; porém não se faça minha vontade, mas a tua.",
           "Dn 6:10": "punha-se de joelhos três vezes ao dia, e orava, e confessava diante de seu Deus, assim como costumava fazer antes.",
           "Lc 18:1": "Jesus lhes disse também uma parábola sobre o dever de sempre orar, e nunca se cansar.", "Cl 1:9": "não paramos de orar por vós", "Tg 5:16": "orai uns pelos outros"}
ERROS = {"Sl 90:12": ("Ensina -nos", "Ensina-nos"), "Sl 34:18": ("e sava os", "e salva os"), "Sl 32:8": ("e de ensinarei", "e te ensinarei"),
         "Pv 3:5-6": ("em todas os teus", "em todos os teus"), "Jo 14:27": ("dá- la", "dá-la"), "Mc 10:51": ("Jesus, lhe", "Jesus lhe")}


def main(caminho):
    livros = json.loads(pathlib.Path(caminho).read_text(encoding="utf-8"))["books"]
    texto = {i: {c["chapter"]: {v["verse"]: v["text"] for v in c["verses"]} for c in l["chapters"]} for i, l in enumerate(livros)}
    saida = []
    for linha in LISTA.strip().splitlines():
        ref, temas = (x.strip() for x in linha.split("|"))
        sigla, cv = ref.split(" "); cap, vs = cv.split(":"); a, _, b = vs.partition("-")
        t = " ".join(texto[LIVROS[sigla]][int(cap)][n].strip() for n in range(int(a), int(b or a) + 1))
        for tabela in (CORTES, ERROS):
            if ref in tabela:
                de, para = tabela[ref]
                assert de in t, f"{ref}: não achei {de!r}"
                t = t.replace(de, para)
        if ref in TRECHOS:
            assert TRECHOS[ref] in t, f"{ref}: trecho mudou"
            t = "(…) " + TRECHOS[ref] + ("" if TRECHOS[ref].endswith(".") else " (…)")
        t = t[0].upper() + t[1:]
        t = t.rstrip(";,: ")
        if t[-1] not in ".!?”)":
            t += "."
        saida.append({"id": len(saida) + 1, "ref": f"{NOMES[sigla]} {cv}", "texto": t, "temas": temas})
    corpo = ",\n".join("  " + json.dumps(x, ensure_ascii=False) for x in saida)
    destino = pathlib.Path(__file__).resolve().parent.parent / "prototipo" / "versiculos.js"
    destino.write_text("// Gerado por ferramentas/gerar_versiculos.py. Texto: Bíblia Livre (CC BY 3.0 BR). Não edite à mão.\n"
                       f"window.VERSICULOS = [\n{corpo}\n];\n", encoding="utf-8")
    print(len(saida), "versículos em", destino)


main(sys.argv[1])
