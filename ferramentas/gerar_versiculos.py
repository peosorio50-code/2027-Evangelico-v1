#!/usr/bin/env python3
"""Gera prototipo/versiculos.js a partir da Bíblia Livre (CC BY 3.0 BR).

Uso: python3 ferramentas/gerar_versiculos.py PorBLivre.json
O arquivo vem de github.com/scrollmapper/bible_databases (formats/json/PorBLivre.json).

A IA escolhe o número de um versículo deste banco. Ela nunca escreve o texto bíblico.
CORTES tira os títulos dos salmos e reduz trechos longos; ERROS corrige falhas de digitação
do arquivo de origem. Qualquer versículo novo passa por aqui e pela revisão pastoral.
"""
import json, pathlib, sys

LIVROS = {"Gn": 0, "Ex": 1, "Nm": 3, "Dt": 4, "Js": 5, "Sl": 18, "Pv": 19, "Is": 22, "Lm": 24, "Mq": 32, "Hc": 34,
          "Mt": 39, "Mc": 40, "Lc": 41, "Jo": 42, "Rm": 44, "1Co": 45, "2Co": 46, "Gl": 47, "Ef": 48, "Fp": 49,
          "Cl": 50, "1Ts": 51, "2Tm": 54, "Hb": 57, "Tg": 58, "1Pe": 59, "1Jo": 61, "Ap": 65}
NOMES = {"Gn": "Gênesis", "Ex": "Êxodo", "Nm": "Números", "Dt": "Deuteronômio", "Js": "Josué", "Sl": "Salmo", "Pv": "Provérbios",
         "Is": "Isaías", "Lm": "Lamentações", "Mq": "Miqueias", "Hc": "Habacuque", "Mt": "Mateus", "Mc": "Marcos", "Lc": "Lucas",
         "Jo": "João", "Rm": "Romanos", "1Co": "1 Coríntios", "2Co": "2 Coríntios", "Gl": "Gálatas", "Ef": "Efésios",
         "Fp": "Filipenses", "Cl": "Colossenses", "1Ts": "1 Tessalonicenses", "2Tm": "2 Timóteo", "Hb": "Hebreus",
         "Tg": "Tiago", "1Pe": "1 Pedro", "1Jo": "1 João", "Ap": "Apocalipse"}

# referência | temas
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
"""
CORTES = {"Sl 121:1-2": ("Cântico dos degraus: ", ""), "Sl 46:1": ("Cântico sobre “Alamote”; para o regente, dos filhos de Coré: ", ""),
          "Sl 127:1": ("Cântico dos degraus, de Salomão: ", ""), "Sl 63:1": ("Salmo de Davi, quando ele estava no deserto de Judá: ", ""),
          "Sl 119:105": ("Nun:", ""), "Sl 68:19": (" (Selá)", "")}
TRECHOS = {"Js 24:15": "eu e minha casa serviremos ao SENHOR.",
           "Fp 3:13-14": "uma coisa faço: esqueço as coisas que ficam para trás, e avanço para as que estão adiante"}
ERROS = {"Sl 90:12": ("Ensina -nos", "Ensina-nos"), "Sl 34:18": ("e sava os", "e salva os"), "Sl 32:8": ("e de ensinarei", "e te ensinarei"),
         "Pv 3:5-6": ("em todas os teus", "em todos os teus"), "Jo 14:27": ("dá- la", "dá-la")}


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
