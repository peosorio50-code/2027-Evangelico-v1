"""Gera em entrega/ os zips que sobem: o do servidor (VPS), o do site (Cloudflare Pages) e o dos criativos.
Uso: python3 ferramentas/empacotar.py"""
import pathlib, re, subprocess, zipfile

RAIZ = pathlib.Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "entrega"
SERVIDOR = ["servidor/manha.py", "servidor/manha_textos.json", "servidor/instalar_ganchos.py", "servidor/teste_manha.py", "servidor/instalar.sh"]
FORA_DO_SITE = {"prompt.js"}  # só carrega dentro do claude.ai; o servidor já tem as instruções da IA

subprocess.run(["node", str(RAIZ / "ferramentas/exportar_textos.js"), "--conferir"], check=True)  # textos do servidor em dia com os do site
SAIDA.mkdir(exist_ok=True)
site = sorted(f for f in (RAIZ / "site").iterdir() if f.name not in FORA_DO_SITE)
for nome, arquivos in (("atualizacao-servidor-manha.zip", [RAIZ / f for f in SERVIDOR]), ("site-cada-manha.zip", site)):
    assert not any(f.name.startswith(".env") or f.name == "servidor.py" for f in arquivos)
    with zipfile.ZipFile(SAIDA / nome, "w", zipfile.ZIP_DEFLATED) as z:
        for f in arquivos:
            i = zipfile.ZipInfo.from_file(f, f.name)  # os atalhos entram com o conteúdo de verdade
            i.compress_type, i.external_attr = zipfile.ZIP_DEFLATED, 0o100644 << 16  # o serviço da VPS pode rodar com outro usuário: precisa conseguir ler
            z.writestr(i, f.read_bytes())
    print(f"entrega/{nome}: {len(arquivos)} arquivos, {(SAIDA / nome).stat().st_size // 1024} KB")
criativos = SAIDA / "criativos"  # feito por criativos/render_estaticos.js e render_videos.js
if criativos.is_dir():
    with zipfile.ZipFile(SAIDA / "criativos-cada-manha.zip", "w", zipfile.ZIP_STORED) as z:  # imagem e vídeo já vêm comprimidos
        pecas = sorted(f for f in criativos.rglob("*") if f.suffix in (".png", ".mp4"))
        for f in pecas:
            z.write(f, f.relative_to(criativos))
        z.write(RAIZ / "docs/ANUNCIOS.md", "ANUNCIOS.md")
    print(f"entrega/criativos-cada-manha.zip: {len(pecas)} peças, {(SAIDA / 'criativos-cada-manha.zip').stat().st_size / 1e6:.1f} MB")
cfg = (RAIZ / "site/config.js").read_text(encoding="utf-8")
for campo in ("CHECKOUT_MENSAL", "CHECKOUT_ANUAL", "PIXEL"):
    if re.search(rf'{campo}: ""', cfg):
        print(f"ATENÇÃO: {campo} está vazio no site/config.js")
