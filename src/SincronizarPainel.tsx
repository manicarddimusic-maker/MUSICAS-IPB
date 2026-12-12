import { useState } from 'react';
import { ativar, desativar, gerarCodigo, normalizarCodigo, sincronizar, useSincronizacao } from './sincronizar';

function haQuanto(t: number | null): string {
  if (!t) return 'ainda não sincronizou';
  const s = Math.round((Date.now() - t) / 1000);
  if (s < 20) return 'agora há pouco';
  if (s < 3600) return `há ${Math.max(1, Math.round(s / 60))} min`;
  if (s < 86400) return `há ${Math.round(s / 3600)} h`;
  return `há ${Math.round(s / 86400)} d`;
}

/** Cartão da tela inicial: liga a sincronização entre os aparelhos (tablet, celular…). */
export default function SincronizarPainel() {
  const sync = useSincronizacao();
  const [aberto, setAberto] = useState(false);
  const [modo, setModo] = useState<'escolha' | 'tenho'>('escolha');
  const [digitado, setDigitado] = useState('');
  const [msg, setMsg] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState(false);
  const [copiado, setCopiado] = useState(false);

  async function criar() {
    setOcupado(true);
    setMsg(null);
    const r = await ativar(gerarCodigo(), false);
    setOcupado(false);
    if (!r.ok) setMsg(r.msg ?? 'Não foi possível ativar.');
  }
  async function entrar() {
    setOcupado(true);
    setMsg(null);
    const r = await ativar(digitado, true);
    setOcupado(false);
    if (!r.ok) setMsg(r.msg ?? 'Não foi possível ativar.');
  }
  async function copiar() {
    if (!sync.codigo) return;
    try {
      await navigator.clipboard.writeText(sync.codigo);
      setCopiado(true);
      window.setTimeout(() => setCopiado(false), 2500);
    } catch {
      setMsg('Não consegui copiar. Anote o código na tela.');
    }
  }

  return (
    <section className="sincronizar">
      <button className="sincronizar-topo" onClick={() => setAberto(!aberto)} aria-expanded={aberto}>
        <span>
          ⇄ Sincronizar entre aparelhos
          {sync.ativo && <small className={`sinc-estado ${sync.fase}`}> · {sync.fase === 'sincronizando' ? 'sincronizando…' : sync.fase === 'erro' ? 'sem conexão' : `ligada, ${haQuanto(sync.ultima)}`}</small>}
        </span>
        <span aria-hidden="true">{aberto ? '▴' : '▾'}</span>
      </button>
      {aberto && (
        <div className="sincronizar-corpo">
          {!sync.ativo ? (
            modo === 'escolha' ? (
              <>
                <p>Suas anotações, tons escolhidos e ordem das folhas ficam iguais no tablet, no celular e no computador.</p>
                <button className="botao-offline" onClick={criar} disabled={ocupado}>
                  {ocupado ? 'Ligando…' : 'Ligar neste aparelho (é o primeiro)'}
                </button>
                <button className="botao-offline claro" onClick={() => setModo('tenho')} disabled={ocupado}>
                  Já liguei em outro aparelho — tenho um código
                </button>
              </>
            ) : (
              <>
                <p>Digite o código que aparece no outro aparelho (em “Sincronizar entre aparelhos”).</p>
                <input className="sinc-codigo" value={digitado} onChange={(e) => setDigitado(normalizarCodigo(e.target.value))} placeholder="ABCD-EFGH-JKLM-NPQR" autoCapitalize="characters" autoCorrect="off" spellCheck={false} maxLength={19} />
                <button className="botao-offline" onClick={entrar} disabled={ocupado || digitado.replace(/-/g, '').length < 16}>
                  {ocupado ? 'Conferindo…' : 'Ligar com este código'}
                </button>
                <button className="botao-offline claro" onClick={() => setModo('escolha')} disabled={ocupado}>
                  Voltar
                </button>
              </>
            )
          ) : (
            <>
              <p>
                Ligada. O código para ligar os outros aparelhos:
                <strong className="sinc-codigo-grande">{sync.codigo}</strong>
              </p>
              <button className="botao-offline claro" onClick={copiar}>
                {copiado ? 'Copiado ✓' : 'Copiar o código'}
              </button>
              <button className="botao-offline" onClick={() => void sincronizar()} disabled={sync.fase === 'sincronizando'}>
                {sync.fase === 'sincronizando' ? 'Sincronizando…' : 'Sincronizar agora'}
              </button>
              <button
                className="botao-offline claro"
                onClick={() => {
                  if (window.confirm('Desligar a sincronização neste aparelho? Suas anotações continuam aqui e nos outros; só deixam de acompanhar uma à outra.')) desativar();
                }}
              >
                Desligar neste aparelho
              </button>
            </>
          )}
          {(msg || sync.msg) && <p className="offline-aviso">{msg ?? sync.msg}</p>}
        </div>
      )}
    </section>
  );
}
