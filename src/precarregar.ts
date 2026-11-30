// Mantém as últimas folhas já baixadas E decodificadas na memória:
// abrir/virar a página mostra a imagem na hora, sem piscar a tela escura.
const guardadas = new Map<string, HTMLImageElement>();
const LIMITE = 14;

export function precarregar(src?: string) {
  if (!src || typeof Image === 'undefined') return;
  const ja = guardadas.get(src);
  if (ja) {
    // marca como "usada agora" (vai para o fim da fila)
    guardadas.delete(src);
    guardadas.set(src, ja);
    return;
  }
  const im = new Image();
  im.decoding = 'async';
  im.src = src;
  im.decode?.().catch(() => {});
  guardadas.set(src, im);
  while (guardadas.size > LIMITE) {
    const velha = guardadas.keys().next().value;
    if (velha === undefined) break;
    guardadas.delete(velha);
  }
}
