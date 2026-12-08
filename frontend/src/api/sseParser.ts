/**
 * 届いた文字をためて、区切り（空行）までそろったイベントだけを取り出す。
 * types に無い種類のイベントは、捨てる（知らない形のものを、画面に流さないため）。
 */
export function createSseParser<TEvent>(types: readonly string[]): (chunk: string) => TEvent[] {
  let buffer = '';
  const known = new Set(types);
  return (chunk: string) => {
    buffer += chunk;
    const blocks = buffer.split('\n\n');
    buffer = blocks.pop() ?? '';
    const events = blocks.map(block => parseBlock(block, known));
    return events.filter(event => event !== null) as TEvent[];
  };
}

function parseBlock(block: string, known: Set<string>): object | null {
  const dataLine = block.split('\n').find(line => line.startsWith('data: '));
  if (dataLine === undefined) return null;
  const parsed: unknown = JSON.parse(dataLine.slice('data: '.length));
  if (typeof parsed !== 'object' || parsed === null) return null;
  const type = (parsed as {type?: unknown}).type;
  return typeof type === 'string' && known.has(type) ? parsed : null;
}
