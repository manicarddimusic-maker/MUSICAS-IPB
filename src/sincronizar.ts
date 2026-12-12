/**
 * Sincronização entre aparelhos (tablet, celular, computador): anotações da folha, tom escolhido de cada música,
 * ordem das folhas e cores de caneta. Cada aparelho continua funcionando sem internet; quando há conexão, as mudanças
 * sobem para o servidor do Hinário e as dos outros aparelhos descem. Em conflito vale a mudança mais recente.
 * O "código de sincronização" (igual nos aparelhos) é o que liga os aparelhos entre si.
 */
import { useSyncExternalStore } from 'react';
import { achatar, apagarAnotSilencioso, gravarAnotSilencioso, lerAnot, todasAnot } from './anotacoes';

export const URL_SYNC: string = (import.meta.env.VITE_SYNC_URL as string | undefined) ?? 'https://hinario-sync-production.up.railway.app';

const K_CODIGO = 'hinario-sync-codigo';
const K_SEQ = 'hinario-sync-seq';
const K_PEND = 'hinario-sync-pend'; // chave do registro -> momento da mudança, ainda não enviada
const K_META = 'hinario-sync-meta'; // chave do registro -> momento da última mudança conhecida
const K_ULTIMA = 'hinario-sync-ultima';

type Estado = { ativo: boolean; codigo: string | null; fase: 'parado' | 'sincronizando' | 'ok' | 'erro'; ultima: number | null; msg: string | null };

const ler = <T,>(k: string, padrao: T): T => {
  try {
    const v = localStorage.getItem(k);
    return v ? (JSON.parse(v) as T) : padrao;
  } catch {
    return padrao;
  }
};
const gravar = (k: string, v: unknown) => {
  try {
    localStorage.setItem(k, JSON.stringify(v));
  } catch {
    /* cheio */
  }
};

let estado: Estado = montarEstado();
const ouvintes = new Set<() => void>();
function montarEstado(): Estado {
  const codigo = localStorage.getItem(K_CODIGO);
  return { ativo: !!codigo, codigo, fase: codigo ? 'parado' : 'parado', ultima: ler<number | null>(K_ULTIMA, null), msg: null };
}
function mudar(p: Partial<Estado>) {
  estado = { ...estado, ...p };
  ouvintes.forEach((f) => f());
}
export function useSincronizacao(): Estado {
  return useSyncExternalStore(
    (f) => {
      ouvintes.add(f);
      return () => ouvintes.delete(f);
    },
    () => estado,
  );
}

/* ---------- o que é sincronizado ---------- */

const observado = (k: string) => k.startsWith('hinario-tom:') || k.startsWith('hinario-ordem:') || k === 'hinario-cores';
let aplicando = false; // enquanto grava o que veio de outro aparelho, não conta como mudança local

function marcar(chave: string, t = Date.now()) {
  if (!estado.ativo) return;
  const pend = ler<Record<string, number>>(K_PEND, {});
  pend[chave] = t;
  gravar(K_PEND, pend);
  const meta = ler<Record<string, number>>(K_META, {});
  meta[chave] = t;
  gravar(K_META, meta);
  agendar(2500);
}

let patchFeito = false;
function observarArmazenamento() {
  if (patchFeito) return;
  patchFeito = true;
  const set = Storage.prototype.setItem;
  const rem = Storage.prototype.removeItem;
  Storage.prototype.setItem = function (k: string, v: string) {
    set.call(this, k, v);
    if (this === localStorage && !aplicando && observado(k)) marcar('ls:' + k);
  };
  Storage.prototype.removeItem = function (k: string) {
    rem.call(this, k);
    if (this === localStorage && !aplicando && observado(k)) marcar('ls:' + k);
  };
}

/* ---------- ir e vir com o servidor ---------- */

let rodando = false;
let denovo = false;
let temporizador: number | undefined;

function agendar(ms: number) {
  window.clearTimeout(temporizador);
  temporizador = window.setTimeout(() => void sincronizar(), ms);
}

type Mudanca = { v?: unknown; t: number; d?: boolean };
type Item = { v?: unknown; t: number; d?: boolean; s: number };
type Resposta = { seq: number; itens: Record<string, Item> };

async function chamar(codigo: string, desde: number, mudancas: Record<string, Mudanca>): Promise<Resposta> {
  const r = await fetch(URL_SYNC + '/api/sync', {
    method: 'POST',
    headers: { 'content-type': 'text/plain', 'x-codigo': codigo },
    body: JSON.stringify({ desde, mudancas }),
  });
  if (!r.ok) throw new Error(r.status === 401 ? 'código inválido' : `servidor respondeu ${r.status}`);
  return (await r.json()) as Resposta;
}

async function montarEnvio(pend: Record<string, number>): Promise<Record<string, Mudanca>> {
  const env: Record<string, Mudanca> = {};
  for (const [chave, t] of Object.entries(pend)) {
    if (chave.startsWith('ls:')) {
      const v = localStorage.getItem(chave.slice(3));
      env[chave] = v === null ? { d: true, t } : { v, t };
    } else if (chave.startsWith('an:')) {
      const a = await lerAnot(chave.slice(3));
      env[chave] = a ? { v: { tracos: a.tracos, src: a.src ?? null }, t: Math.max(t, a.em ?? 0) } : { d: true, t };
    }
  }
  return env;
}

/** Aplica o que veio do servidor; devolve false se algo não deu para aplicar agora (tenta de novo na próxima). */
async function aplicar(itens: Record<string, Item>, pend: Record<string, number>): Promise<boolean> {
  const meta = ler<Record<string, number>>(K_META, {});
  let tudo = true;
  for (const [chave, it] of Object.entries(itens)) {
    if ((pend[chave] ?? 0) >= it.t) continue; // a mudança daqui é mais nova e ainda vai subir
    try {
      if (chave.startsWith('ls:')) {
        if ((meta[chave] ?? 0) >= it.t) continue;
        const k = chave.slice(3);
        aplicando = true;
        try {
          if (it.d) localStorage.removeItem(k);
          else localStorage.setItem(k, String(it.v));
        } finally {
          aplicando = false;
        }
        meta[chave] = it.t;
      } else if (chave.startsWith('an:')) {
        const key = chave.slice(3);
        const local = await lerAnot(key);
        if (local && local.em >= it.t) continue;
        if (it.d) {
          await apagarAnotSilencioso(key);
        } else {
          const v = it.v as { tracos: never[]; src: string | null };
          const src = v.src ?? key;
          const flat = await achatar({ src, tracos: [] }, v.tracos);
          await gravarAnotSilencioso({ key, tracos: v.tracos, flat, em: it.t, src: v.src ?? undefined });
        }
        meta[chave] = it.t;
      }
    } catch {
      tudo = false; // por exemplo, a imagem da folha ainda não está neste aparelho
    }
  }
  gravar(K_META, meta);
  return tudo;
}

export async function sincronizar(): Promise<void> {
  if (!estado.ativo || !estado.codigo) return;
  if (rodando) {
    denovo = true;
    return;
  }
  if (typeof navigator !== 'undefined' && navigator.onLine === false) return;
  rodando = true;
  mudar({ fase: 'sincronizando', msg: null });
  try {
    const pend = ler<Record<string, number>>(K_PEND, {});
    const envio = await montarEnvio(pend);
    const desde = Number(localStorage.getItem(K_SEQ)) || 0;
    const r = await chamar(estado.codigo, desde, envio);
    // o que foi enviado deixou de estar pendente (se não mudou de novo durante o envio)
    const agora = ler<Record<string, number>>(K_PEND, {});
    for (const [c, t] of Object.entries(pend)) if (agora[c] === t) delete agora[c];
    gravar(K_PEND, agora);
    const ok = await aplicar(r.itens, agora);
    if (ok) localStorage.setItem(K_SEQ, String(r.seq));
    const ultima = Date.now();
    gravar(K_ULTIMA, ultima);
    mudar({ fase: 'ok', ultima, msg: ok ? null : 'Algumas folhas ainda não foram salvas neste aparelho; vou tentar de novo.' });
    if (Object.keys(r.itens).length) window.dispatchEvent(new Event('hinario-sync-aplicado'));
  } catch (e) {
    mudar({ fase: 'erro', msg: (e as Error).message === 'Failed to fetch' ? 'Sem conexão com o servidor agora.' : (e as Error).message });
  } finally {
    rodando = false;
    if (denovo) {
      denovo = false;
      agendar(800);
    }
  }
}

/* ---------- ativar / desativar ---------- */

const ALFABETO = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';
export function gerarCodigo(): string {
  const b = new Uint8Array(16);
  crypto.getRandomValues(b);
  const c = Array.from(b, (x) => ALFABETO[x % ALFABETO.length]).join('');
  return `${c.slice(0, 4)}-${c.slice(4, 8)}-${c.slice(8, 12)}-${c.slice(12, 16)}`;
}

export function normalizarCodigo(txt: string): string {
  const s = txt.toUpperCase().replace(/[^A-Z0-9]/g, '');
  return s.match(/.{1,4}/g)?.join('-') ?? '';
}

/** Marca tudo que já existe neste aparelho como "para enviar" (as anotações com a data real em que foram feitas). */
async function marcarTudoLocal() {
  const pend = ler<Record<string, number>>(K_PEND, {});
  for (let i = 0; i < localStorage.length; i++) {
    const k = localStorage.key(i);
    if (k && observado(k) && !(('ls:' + k) in pend)) pend['ls:' + k] = 1; // data antiga: não atropela o que já está no servidor
  }
  for (const a of await todasAnot()) pend['an:' + a.key] = a.em ?? 1;
  gravar(K_PEND, pend);
}

/** Liga a sincronização com um código. Se "existente", confere antes se o código já tem dados (evita digitar errado). */
export async function ativar(codigo: string, existente: boolean): Promise<{ ok: boolean; msg?: string }> {
  const c = normalizarCodigo(codigo);
  if (c.replace(/-/g, '').length < 16) return { ok: false, msg: 'O código tem 16 letras e números (ex.: ABCD-EFGH-JKLM-NPQR).' };
  try {
    if (existente) {
      const r = await chamar(c, 0, {});
      if (r.seq === 0) return { ok: false, msg: 'Não encontrei nada com esse código. Confira se está igual ao do outro aparelho.' };
    }
  } catch (e) {
    return { ok: false, msg: (e as Error).message === 'Failed to fetch' ? 'Sem conexão agora. Tente de novo com internet.' : (e as Error).message };
  }
  localStorage.setItem(K_CODIGO, c);
  localStorage.removeItem(K_SEQ);
  mudar({ ativo: true, codigo: c, fase: 'parado', msg: null });
  await marcarTudoLocal();
  await sincronizar();
  return { ok: true };
}

export function desativar() {
  [K_CODIGO, K_SEQ, K_PEND, K_META, K_ULTIMA].forEach((k) => localStorage.removeItem(k));
  mudar({ ativo: false, codigo: null, fase: 'parado', ultima: null, msg: null });
}

/** Chamada uma vez ao abrir o app (os ouvintes só agem quando a sincronização está ligada). */
let iniciou = false;
export function iniciarSincronizacao() {
  if (iniciou) return;
  iniciou = true;
  observarArmazenamento();
  window.addEventListener('hinario-anot', ((e: CustomEvent<{ key: string; apagou: boolean }>) => {
    if (estado.ativo) marcar('an:' + e.detail.key);
  }) as EventListener);
  const tentar = () => {
    if (estado.ativo && document.visibilityState === 'visible') void sincronizar();
  };
  document.addEventListener('visibilitychange', tentar);
  window.addEventListener('online', tentar);
  window.addEventListener('focus', tentar);
  window.setInterval(tentar, 45000);
  if (estado.ativo) agendar(1500);
}
