// Servidor de sincronização do Hinário: guarda, por "código", as anotações, tons e ordens de folhas
// para que o tablet, o celular e o computador mostrem sempre o mesmo. Sem dependências.
// POST /api/sync  { desde: <número>, mudancas: { chave: { v, t, d? } } }  (cabeçalho x-codigo)
//   -> { seq, itens: { chave: { v, t, d?, s } } }   (só o que mudou depois de "desde")
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const PORTA = Number(process.env.PORT || 8080);
const PASTA = process.env.DADOS || '/data';
const MAX_CORPO = 40 * 1024 * 1024;
const MAX_ESPACOS = 20;
fs.mkdirSync(PASTA, { recursive: true });

const memoria = new Map(); // hash -> { seq, itens }

const hashDe = (codigo) => crypto.createHash('sha256').update('hinario:' + codigo).digest('hex').slice(0, 40);
const arquivoDe = (h) => path.join(PASTA, h + '.json');

function carregar(h) {
  if (memoria.has(h)) return memoria.get(h);
  let e = null;
  try {
    e = JSON.parse(fs.readFileSync(arquivoDe(h), 'utf8'));
  } catch {
    e = null;
  }
  if (e) memoria.set(h, e);
  return e;
}

function salvar(h, e) {
  const tmp = arquivoDe(h) + '.tmp';
  fs.writeFileSync(tmp, JSON.stringify(e));
  fs.renameSync(tmp, arquivoDe(h));
}

function cabecalhos(extra = {}) {
  return {
    'access-control-allow-origin': '*',
    'access-control-allow-headers': 'content-type, x-codigo',
    'access-control-allow-methods': 'POST, GET, OPTIONS',
    'access-control-max-age': '86400',
    'cache-control': 'no-store',
    ...extra,
  };
}

function responder(res, status, corpo) {
  res.writeHead(status, cabecalhos({ 'content-type': 'application/json; charset=utf-8' }));
  res.end(JSON.stringify(corpo));
}

const servidor = http.createServer((req, res) => {
  if (req.method === 'OPTIONS') {
    res.writeHead(204, cabecalhos());
    return res.end();
  }
  const url = new URL(req.url, 'http://x');
  if (url.pathname === '/' || url.pathname === '/saude') return responder(res, 200, { ok: true, servico: 'hinario-sync' });
  if (url.pathname !== '/api/sync' || req.method !== 'POST') return responder(res, 404, { erro: 'nao encontrado' });

  const codigo = String(req.headers['x-codigo'] || '').trim().toUpperCase();
  if (!/^[A-Z0-9-]{12,64}$/.test(codigo)) return responder(res, 401, { erro: 'código inválido' });

  const partes = [];
  let tamanho = 0;
  let estourou = false;
  req.on('data', (c) => {
    tamanho += c.length;
    if (tamanho > MAX_CORPO) {
      estourou = true;
      return;
    }
    partes.push(c);
  });
  req.on('end', () => {
    if (estourou) return responder(res, 413, { erro: 'muito grande' });
    let corpo;
    try {
      corpo = JSON.parse(Buffer.concat(partes).toString('utf8') || '{}');
    } catch {
      return responder(res, 400, { erro: 'json inválido' });
    }
    const h = hashDe(codigo);
    let e = carregar(h);
    if (!e) {
      const existentes = fs.readdirSync(PASTA).filter((f) => f.endsWith('.json')).length;
      if (existentes >= MAX_ESPACOS) return responder(res, 403, { erro: 'limite de espaços' });
      e = { seq: 0, itens: {} };
    }
    let mudou = false;
    const mud = corpo.mudancas && typeof corpo.mudancas === 'object' ? corpo.mudancas : {};
    for (const [chave, m] of Object.entries(mud)) {
      if (!m || typeof m.t !== 'number' || chave.length > 400) continue;
      const atual = e.itens[chave];
      if (atual && atual.t >= m.t) continue; // vale o mais recente
      e.seq += 1;
      e.itens[chave] = m.d ? { d: true, t: m.t, s: e.seq } : { v: m.v, t: m.t, s: e.seq };
      mudou = true;
    }
    if (mudou) {
      memoria.set(h, e);
      salvar(h, e);
    }
    const desde = Number(corpo.desde) || 0;
    const itens = {};
    for (const [chave, it] of Object.entries(e.itens)) if (it.s > desde) itens[chave] = it;
    responder(res, 200, { seq: e.seq, itens });
  });
  req.on('error', () => responder(res, 400, { erro: 'falha ao ler' }));
});

servidor.listen(PORTA, '0.0.0.0', () => console.log('hinario-sync na porta', PORTA, 'dados em', PASTA));
