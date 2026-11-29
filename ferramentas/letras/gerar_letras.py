#!/usr/bin/env python3
"""Gera public/data/letras.json (id do item -> texto da letra) para a busca por trecho.

Uso: python3 ferramentas/letras/gerar_letras.py [pasta_com_ocr]
A pasta de OCR tem um .txt por imagem, nomeado com a rota trocando '/' por '_'
(ex.: public_midias_h001_xxx.jpg.txt), gerado com: tesseract IMG - -l por --psm 4
Linhas só de cifras (A9 E/A Dm7 ...) são removidas para que a frase fique em sequência.
"""
import json, os, re, sys, unicodedata

OCR = sys.argv[1] if len(sys.argv) > 1 else "/tmp/ocr"
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CIFRA = re.compile(r"^[A-G][#b]?(m|maj|min|dim|aug|sus|add|M)?\d*([#b+\-]\d*)?(/[A-G][#b]?)?[°º•]?\d*$")


def linha_de_cifra(linha: str) -> bool:
    toks = [t for t in re.split(r"[\s|()\[\]]+", linha) if t and not re.fullmatch(r"x?\d+x?|-+|\.+", t, re.I)]
    if not toks:
        return True
    ok = sum(1 for t in toks if CIFRA.match(t))
    return ok / len(toks) >= 0.7 and ok >= 1


def limpar(texto: str) -> str:
    saida = []
    for linha in texto.splitlines():
        if linha_de_cifra(linha):
            continue
        saida.append(linha)
    t = unicodedata.normalize("NFC", " ".join(saida)).lower()
    t = re.sub(r"[^0-9a-zà-öø-ÿ]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def main():
    cat = json.load(open(os.path.join(RAIZ, "public/data/catalogo.json")))
    saida = {}
    for s in cat["secoes"]:
        for it in s["itens"]:
            partes = []
            for p in it["paginas"]:
                f = os.path.join(OCR, ("public" + p["img"]).replace("/", "_") + ".txt")
                if os.path.exists(f):
                    t = limpar(open(f, errors="ignore").read())
                    if t:
                        partes.append(t)
            if partes:
                saida[it["id"]] = " | ".join(partes)
    destino = os.path.join(RAIZ, "public/data/letras.json")
    json.dump(saida, open(destino, "w"), ensure_ascii=False, separators=(",", ":"))
    print(f"letras: {len(saida)} itens, {os.path.getsize(destino)//1024} KB")


main()
