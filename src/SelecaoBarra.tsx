import { useLocation } from 'react-router-dom';
import { abrirPainelSelecao, definirModoEscolha, limparSelecao, useSelecao } from './selecao';

/** Faixa fixa no pé das listas: quantas músicas já estão escolhidas e o botão para gerar o PDF. */
export default function SelecaoBarra() {
  const { lista, modo } = useSelecao();
  const { pathname } = useLocation();
  const partes = pathname.split('/').filter(Boolean);
  const emLista = partes.length === 0 || partes.length === 1 || (partes.length === 2 && partes[0] === 'livro');
  if (!emLista || (!modo && lista.length === 0)) return null;
  return (
    <div className="selecao-barra" role="region" aria-label="Músicas escolhidas para o PDF">
      <span className="selecao-contagem">
        {lista.length} {lista.length === 1 ? 'escolhida' : 'escolhidas'}
      </span>
      <button className="selecao-gerar" onClick={() => abrirPainelSelecao(true)} disabled={lista.length === 0}>
        Gerar PDF
      </button>
      <button onClick={() => abrirPainelSelecao(true)} disabled={lista.length === 0}>
        Ver lista
      </button>
      {lista.length > 0 && <button onClick={limparSelecao}>Limpar</button>}
      {modo && <button onClick={() => definirModoEscolha(false)}>Concluir</button>}
    </div>
  );
}
