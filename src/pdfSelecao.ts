import { Item, Pagina, Secao, chaveTomDaFolha } from './catalogo';
import { lerAnotDaFolha } from './anotacoes';
import { camadaDeCifras, carregarCifras, fonteDasCifras, lerSemitons, situacaoDoTom } from './cifras';
import { nomeTom, tomTransposto } from './tom';
import type { FolhaParaPdf } from './exportarPdf';

/** As folhas na ordem em que a pessoa deixou no leitor (ordem salva), ou na ordem original. */
export function folhasNaOrdem(secaoId: string, item: Item): Pagina[] {
  let ordem: string[] | null = null;
  try {
    const v = JSON.parse(localStorage.getItem(`hinario-ordem:${secaoId}:${item.id}`) || 'null');
    ordem = Array.isArray(v) ? v : null;
  } catch {
    ordem = null;
  }
  if (!ordem) return item.paginas;
  const mapa = new Map(item.paginas.map((p) => [p.img, p]));
  const nova = ordem.filter((u) => mapa.has(u)).map((u) => mapa.get(u)!);
  item.paginas.forEach((p) => {
    if (!nova.includes(p)) nova.push(p);
  });
  return nova;
}

/** Resumo do que uma música tem de especial (tom trocado / anotações), para o painel avisar. */
export type ResumoMusica = { temTom: boolean; temNotas: boolean };

/**
 * As folhas de uma música prontas para o PDF: no tom que a pessoa está usando e com as anotações dela
 * (o mesmo que o botão "PDF" dentro da música faz).
 */
export async function folhasDaMusica(secao: Secao, item: Item, op: { tom: boolean; notas: boolean }): Promise<FolhaParaPdf[]> {
  const paginas = folhasNaOrdem(secao.id, item);
  const tons = paginas.map((p) => lerSemitons(secao.id, item.id, chaveTomDaFolha(p)));
  const cifras = op.tom && tons.some((n) => n !== 0) ? await carregarCifras(secao.id) : null;
  const folhas: FolhaParaPdf[] = [];
  for (let i = 0; i < paginas.length; i++) {
    const p = paginas[i];
    const f: FolhaParaPdf = { pagina: p };
    if (op.notas) {
      const a = await lerAnotDaFolha(p).catch(() => undefined);
      if (a?.tracos?.length) f.tracos = a.tracos;
    }
    if (cifras && tons[i] !== 0) {
      const s = situacaoDoTom(cifras, paginas, i, item.tom, tons[i]);
      if (s.temCifras && s.folha) {
        await fonteDasCifras(s.folha);
        f.camada = camadaDeCifras(s.folha, s.transpor);
        if (s.tomOriginal) f.tom = nomeTom(tomTransposto(s.tomOriginal, tons[i]));
      }
    }
    folhas.push(f);
  }
  return folhas;
}

/** Só olha (sem montar nada pesado): a música está num tom diferente do original ou tem anotações? */
export async function resumoDaMusica(secao: Secao, item: Item): Promise<ResumoMusica> {
  const paginas = folhasNaOrdem(secao.id, item);
  const temTom = paginas.some((p) => lerSemitons(secao.id, item.id, chaveTomDaFolha(p)) !== 0);
  let temNotas = false;
  for (const p of paginas) {
    const a = await lerAnotDaFolha(p).catch(() => undefined);
    if (a?.tracos?.length) {
      temNotas = true;
      break;
    }
  }
  return { temTom, temNotas };
}
