import type {AskEvent} from './askTypes';

const EVENT_TYPES = new Set(['status', 'text', 'a2ui', 'cards', 'error', 'done']);

/** 届いた文字をためて、区切り（空行）までそろったイベントだけを取り出す。 */
export function createSseParser(): (chunk: string) => AskEvent[] {
  let buffer = '';
  return (chunk: string) => {
    buffer += chunk;
    const blocks = buffer.split('\n\n');
    buffer = blocks.pop() ?? '';
    return blocks.map(parseBlock).filter((event): event is AskEvent => event !== null);
  };
}

function parseBlock(block: string): AskEvent | null {
  const dataLine = block.split('\n').find(line => line.startsWith('data: '));
  if (dataLine === undefined) return null;
  const parsed: unknown = JSON.parse(dataLine.slice('data: '.length));
  if (!isAskEvent(parsed)) return null;
  return parsed;
}

function isAskEvent(value: unknown): value is AskEvent {
  if (typeof value !== 'object' || value === null) return false;
  const type = (value as {type?: unknown}).type;
  return typeof type === 'string' && EVENT_TYPES.has(type);
}
