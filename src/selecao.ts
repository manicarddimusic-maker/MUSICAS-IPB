import { useSyncExternalStore } from 'react';

/** Músicas escolhidas para o PDF — pode misturar cards (seções) diferentes e fica guardada no aparelho. */
/** `so`: só estas folhas (endereços das imagens) entram no PDF; sem `so` = todas as folhas da música. */
export type Escolha = { secao: string; item: string; so?: string[] };

type Estado = { lista: Escolha[]; modo: boolean; painel: boolean };

const CHAVE = 'hinario-selecao-pdf';

function ler(): Escolha[] {
  try {
    const v = JSON.parse(localStorage.getItem(CHAVE) || '[]');
    return Array.isArray(v) ? v.filter((e) => e && typeof e.secao === 'string' && typeof e.item === 'string' && (e.so === undefined || (Array.isArray(e.so) && e.so.length > 0))) : [];
  } catch {
    return [];
  }
}

let estado: Estado = { lista: ler(), modo: false, painel: false };
const ouvintes = new Set<() => void>();

function mudar(p: Partial<Estado>) {
  estado = { ...estado, ...p };
  if (p.lista) {
    try {
      if (p.lista.length) localStorage.setItem(CHAVE, JSON.stringify(p.lista));
      else localStorage.removeItem(CHAVE);
    } catch {
      /* sem armazenamento */
    }
  }
  ouvintes.forEach((f) => f());
}

export function useSelecao(): Estado {
  return useSyncExternalStore(
    (f) => {
      ouvintes.add(f);
      return () => ouvintes.delete(f);
    },
    () => estado,
  );
}

const igual = (e: Escolha, secao: string, item: string) => e.secao === secao && e.item === item;
export const estaMarcada = (lista: Escolha[], secao: string, item: string) => lista.some((e) => igual(e, secao, item));

export function alternarMusica(secao: string, item: string) {
  mudar({ lista: estaMarcada(estado.lista, secao, item) ? estado.lista.filter((e) => !igual(e, secao, item)) : [...estado.lista, { secao, item }] });
}
export function marcarVarias(secao: string, itens: string[]) {
  const novas = itens.filter((i) => !estaMarcada(estado.lista, secao, i)).map((i) => ({ secao, item: i }));
  if (novas.length) mudar({ lista: [...estado.lista, ...novas] });
}
export function desmarcarVarias(secao: string, itens: string[]) {
  const fora = new Set(itens);
  mudar({ lista: estado.lista.filter((e) => !(e.secao === secao && fora.has(e.item))) });
}
export function removerDaSelecao(indice: number) {
  mudar({ lista: estado.lista.filter((_, i) => i !== indice) });
}
export function moverNaSelecao(indice: number, delta: -1 | 1) {
  const j = indice + delta;
  if (j < 0 || j >= estado.lista.length) return;
  const nova = [...estado.lista];
  [nova[indice], nova[j]] = [nova[j], nova[indice]];
  mudar({ lista: nova });
}
export const limparSelecao = () => mudar({ lista: [] });
export const definirModoEscolha = (modo: boolean) => mudar({ modo });
export const abrirPainelSelecao = (painel: boolean) => mudar({ painel });

/** Escolhe quais folhas da música entram no PDF (undefined = todas). */
export function definirFolhasEscolhidas(indice: number, so: string[] | undefined) {
  mudar({ lista: estado.lista.map((e, i) => (i === indice ? { secao: e.secao, item: e.item, ...(so ? { so } : {}) } : e)) });
}
