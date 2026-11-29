import { useEffect, useState } from 'react';
import { caminho } from './ambiente';

export type LetraIndexada = { orig: string; idx: string };
let letrasCache: Record<string, LetraIndexada> | null = null;
let letrasPedido: Promise<void> | null = null;

/** Carrega (uma vez) o texto das letras, só quando a pessoa digita uma frase. */
export function useLetras(ativo: boolean): Record<string, LetraIndexada> | null {
  const [, forcar] = useState(0);
  useEffect(() => {
    if (!ativo || letrasCache || letrasPedido) return;
    letrasPedido = fetch(caminho('/data/letras.json'))
      .then((r) => r.json() as Promise<Record<string, string>>)
      .then((j) => {
        const m: Record<string, LetraIndexada> = {};
        for (const [id, t] of Object.entries(j)) {
          // normalizar letra por letra mantém o mesmo tamanho do texto original
          m[id] = { orig: t, idx: ' ' + t.replace(/[\u00c0-\u017f]/g, (c) => c.normalize('NFD').replace(/[\u0300-\u036f]/g, '')) };
        }
        letrasCache = m;
        forcar((n) => n + 1);
      })
      .catch(() => {
        letrasPedido = null;
      });
  }, [ativo]);
  return letrasCache;
}
