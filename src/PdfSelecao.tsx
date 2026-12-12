import { useEffect, useMemo, useState } from 'react';
import { Catalogo, Item, Secao, rotuloItem } from './catalogo';
import { baixarBlob, gerarPdfSelecao, nomeArquivoPdfSelecao } from './exportarPdf';
import { folhasDaMusica, folhasNaOrdem, resumoDaMusica } from './pdfSelecao';
import { abrirPainelSelecao, definirFolhasEscolhidas, limparSelecao, moverNaSelecao, removerDaSelecao, useSelecao } from './selecao';

type Estado = { fase: 'escolhendo' } | { fase: 'gerando'; feitos: number; total: number } | { fase: 'pronto'; blob: Blob; nome: string } | { fase: 'erro'; msg: string };

const tamanho = (b: number) => (b >= 1e6 ? `${(b / 1e6).toFixed(1).replace('.', ',')} MB` : `${Math.max(1, Math.round(b / 1024))} KB`);

/** Painel "Meu PDF": mostra as músicas escolhidas (de qualquer card), deixa trocar a ordem e gera um PDF só com elas. */
export default function PdfSelecao({ catalogo }: { catalogo: Catalogo }) {
  const { lista } = useSelecao();
  const musicas = useMemo(
    () =>
      lista
        .map((e, indice) => {
          const secao = catalogo.secoes.find((s) => s.id === e.secao);
          const item = secao?.itens.find((i) => i.id === e.item);
          return secao && item ? { secao, item, indice, so: e.so } : null;
        })
        .filter((m): m is { secao: Secao; item: Item; indice: number; so: string[] | undefined } => !!m),
    [lista, catalogo],
  );
  const [comTom, setComTom] = useState(true);
  const [comNotas, setComNotas] = useState(true);
  const [comCapa, setComCapa] = useState(false);
  const [estado, setEstado] = useState<Estado>({ fase: 'escolhendo' });
  const [msg, setMsg] = useState<string | null>(null);
  const [abertas, setAbertas] = useState<Set<number>>(new Set());
  const [resumo, setResumo] = useState<{ tom: number; notas: number }>({ tom: 0, notas: 0 });

  // quantas músicas escolhidas estão em outro tom / têm anotações (para as opções só aparecerem quando servem)
  useEffect(() => {
    let vivo = true;
    (async () => {
      let tom = 0;
      let notas = 0;
      for (const m of musicas) {
        const r = await resumoDaMusica(m.secao, m.item);
        if (r.temTom) tom += 1;
        if (r.temNotas) notas += 1;
      }
      if (vivo) setResumo({ tom, notas });
    })();
    return () => {
      vivo = false;
    };
  }, [musicas]);

  // mudou a lista: o PDF pronto deixou de valer
  useEffect(() => {
    setEstado((e) => (e.fase === 'pronto' || e.fase === 'erro' ? { fase: 'escolhendo' } : e));
    setMsg(null);
  }, [lista]);

  async function gerar() {
    if (!musicas.length) return;
    setMsg(null);
    setEstado({ fase: 'gerando', feitos: 0, total: musicas.reduce((n, m) => n + (m.so ? m.so.length : m.item.paginas.length), 0) });
    try {
      const entradas = [];
      for (const m of musicas) {
        const todas = await folhasDaMusica(m.secao, m.item, { tom: comTom, notas: comNotas });
        entradas.push({ secao: m.secao, item: m.item, folhas: m.so ? todas.filter((f) => m.so!.includes(f.pagina.img)) : todas });
      }
      const blob = await gerarPdfSelecao(entradas, { capa: comCapa }, (feitos, total) => setEstado({ fase: 'gerando', feitos, total }));
      setEstado({ fase: 'pronto', blob, nome: nomeArquivoPdfSelecao(musicas.length) });
    } catch (e) {
      setEstado({ fase: 'erro', msg: (e as Error).message || 'Não foi possível gerar o PDF.' });
    }
  }

  const nav = navigator as Navigator & { canShare?: (d: ShareData) => boolean };
  const podeCompartilhar = typeof nav.share === 'function' && !!nav.canShare?.({ files: [new File([''], 'a.pdf', { type: 'application/pdf' })] });

  async function compartilhar() {
    if (estado.fase !== 'pronto') return;
    try {
      await navigator.share({ files: [new File([estado.blob], estado.nome, { type: 'application/pdf' })], title: estado.nome.replace(/\.pdf$/, '') });
    } catch (e) {
      if ((e as Error).name !== 'AbortError') setMsg('Não deu para abrir o compartilhamento. Use “Baixar o PDF”.');
    }
  }
  async function baixar() {
    if (estado.fase !== 'pronto') return;
    try {
      await baixarBlob(estado.blob, estado.nome);
      setMsg('PDF baixado ✓');
    } catch (e) {
      setMsg((e as Error).message || 'Não foi possível baixar.');
    }
  }

  const ocupado = estado.fase === 'gerando';
  return (
    <div className="pdf-musica-fundo" role="presentation" onPointerDown={() => !ocupado && abrirPainelSelecao(false)}>
      <div className="pdf-musica pdf-selecao" role="dialog" aria-label="PDF das músicas escolhidas" onPointerDown={(e) => e.stopPropagation()}>
        <header>
          <strong>PDF das músicas escolhidas</strong>
          <button className="painel-tom-fechar" onClick={() => abrirPainelSelecao(false)} disabled={ocupado} aria-label="Fechar">
            ✕
          </button>
        </header>

        {musicas.length === 0 ? (
          <p className="pdf-musica-aviso">Nenhuma música escolhida ainda. Toque em “Escolher músicas para o PDF” em qualquer lista e marque as que quiser.</p>
        ) : (
          <ol className="selecao-lista">
            {musicas.map((m, k) => (
              <li key={m.secao.id + '/' + m.item.id}>
                <span className="selecao-nome">
                  <small>{m.secao.id === 'hinos' ? 'Hinos – Partitura' : m.secao.titulo}</small>
                  {rotuloItem(m.secao, m.item) !== m.item.titulo ? `${rotuloItem(m.secao, m.item)} · ` : ''}
                  {m.item.titulo}
                </span>
                {m.item.paginas.length > 1 && (
                  <button className="selecao-folhas" onClick={() => setAbertas((a) => { const n = new Set(a); n.has(m.indice) ? n.delete(m.indice) : n.add(m.indice); return n; })} disabled={ocupado} aria-expanded={abertas.has(m.indice)}>
                    {m.so && m.so.length < m.item.paginas.length ? `${m.so.length} de ${m.item.paginas.length} folhas` : `Todas as ${m.item.paginas.length} folhas`} {abertas.has(m.indice) ? '▴' : '▾'}
                  </button>
                )}
                <span className="selecao-acoes">
                  <button onClick={() => moverNaSelecao(m.indice, -1)} disabled={ocupado || k === 0} aria-label="Subir na ordem">
                    ↑
                  </button>
                  <button onClick={() => moverNaSelecao(m.indice, 1)} disabled={ocupado || k === musicas.length - 1} aria-label="Descer na ordem">
                    ↓
                  </button>
                  <button onClick={() => removerDaSelecao(m.indice)} disabled={ocupado} aria-label="Tirar da seleção">
                    ✕
                  </button>
                </span>
                {m.item.paginas.length > 1 && abertas.has(m.indice) && (
                  <div className="selecao-folhas-lista" role="group" aria-label="Folhas desta música">
                    {folhasNaOrdem(m.secao.id, m.item).map((pg, n) => {
                      const marcada = !m.so || m.so.includes(pg.img);
                      const todas = folhasNaOrdem(m.secao.id, m.item).map((x) => x.img);
                      const atuais = m.so ?? todas;
                      return (
                        <label key={pg.img + n} className={marcada ? 'on' : undefined}>
                          <input
                            type="checkbox"
                            checked={marcada}
                            disabled={ocupado || (marcada && atuais.length === 1)}
                            onChange={() => {
                              const novo = marcada ? atuais.filter((u) => u !== pg.img) : todas.filter((u) => u === pg.img || atuais.includes(u));
                              definirFolhasEscolhidas(m.indice, novo.length === todas.length ? undefined : novo);
                            }}
                          />
                          <img src={pg.img} alt="" loading="lazy" />
                          <span>{pg.nome ? pg.nome : `Folha ${n + 1}`}</span>
                        </label>
                      );
                    })}
                    <button className="selecao-todas" onClick={() => definirFolhasEscolhidas(m.indice, undefined)} disabled={ocupado || !m.so}>
                      Marcar todas
                    </button>
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}

        {musicas.length > 0 && (
          <div className="pdf-musica-opcoes">
            {resumo.tom > 0 && (
              <label>
                <input type="checkbox" checked={comTom} onChange={(e) => setComTom(e.target.checked)} disabled={ocupado} />
                <span>Cifras no tom escolhido ({resumo.tom} {resumo.tom === 1 ? 'música está' : 'músicas estão'} em outro tom)</span>
              </label>
            )}
            {resumo.notas > 0 && (
              <label>
                <input type="checkbox" checked={comNotas} onChange={(e) => setComNotas(e.target.checked)} disabled={ocupado} />
                <span>Com as minhas anotações ({resumo.notas})</span>
              </label>
            )}
            <label>
              <input type="checkbox" checked={comCapa} onChange={(e) => setComCapa(e.target.checked)} disabled={ocupado} />
              <span>Incluir capa</span>
            </label>
          </div>
        )}

        {estado.fase === 'gerando' && (
          <p className="pdf-musica-estado" role="status">
            Gerando o PDF… folha {Math.min(estado.feitos + 1, estado.total)} de {estado.total}
          </p>
        )}
        {estado.fase === 'erro' && (
          <p className="pdf-musica-estado erro" role="alert">
            {estado.msg}
          </p>
        )}
        {estado.fase === 'pronto' && (
          <p className="pdf-musica-estado" role="status">
            PDF pronto · {tamanho(estado.blob.size)}
          </p>
        )}

        <div className="pdf-musica-botoes">
          {estado.fase === 'pronto' ? (
            <>
              {podeCompartilhar && (
                <button className="principal" onClick={compartilhar}>
                  ⇪ Compartilhar / Salvar em Arquivos
                </button>
              )}
              <button className={podeCompartilhar ? undefined : 'principal'} onClick={baixar}>
                ⬇ Baixar o PDF
              </button>
            </>
          ) : (
            <button className="principal" onClick={gerar} disabled={ocupado || musicas.length === 0}>
              {ocupado ? 'Gerando…' : `Gerar PDF (${musicas.length} ${musicas.length === 1 ? 'música' : 'músicas'})`}
            </button>
          )}
          {musicas.length > 0 && (
            <button onClick={limparSelecao} disabled={ocupado}>
              Limpar a seleção
            </button>
          )}
        </div>
        {msg && (
          <p className="pdf-musica-aviso" role="status">
            {msg}
          </p>
        )}
      </div>
    </div>
  );
}
