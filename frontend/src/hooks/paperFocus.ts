import type {Highlight} from '../api/paperChatTypes';
import type {PaperChatLine} from './usePaperChat';

/** いま論文の上に出しているマーカーと、その中で見せたい 1 つ。key は、同じものを選び直したときにも変わる。 */
export type PaperFocus = {highlights: Highlight[]; index: number; key: string};

export type Picked = {lineId: string; index: number; tick: number};

/** 利用者が選んだものがあれば、それ。無ければ、いちばん新しい回答の、最初のマーカー。 */
export function currentFocus(lines: PaperChatLine[], picked: Picked | null): PaperFocus | null {
  const answers = lines.filter(line => line.role === 'assistant' && line.highlights.length > 0);
  const line = picked === null ? answers.at(-1) : answers.find(answer => answer.id === picked.lineId);
  if (line === undefined || line.role !== 'assistant') return null;
  const index = picked?.index ?? 0;
  return {highlights: line.highlights, index, key: `${line.id}:${index}:${picked?.tick ?? 0}`};
}
