import type {AssistantItem, ChatItem} from './conversationTypes';

export type ResultsView =
  | {kind: 'empty'; hint: string}
  | {kind: 'cards'; item: AssistantItem};

const BEFORE_SEARCH = '検索内容を送ると、ここに論文が表示されます';
const BEFORE_FIELD = '分野を選ぶと、ここに論文が表示されます';

/** 一覧の側に何を出すかを決める。いちばん新しい「カードを出した発言」か「部品を出した発言」で決まる。 */
export function pickResults(items: ChatItem[]): ResultsView {
  const answers = items.filter((item): item is AssistantItem => item.role === 'assistant');
  const firstSurface = answers.flatMap(item => item.surfaceIds)[0];
  for (const item of [...answers].reverse()) {
    if (item.cards.length > 0) return {kind: 'cards', item};
    const last = item.surfaceIds.at(-1);
    if (last !== undefined) return {kind: 'empty', hint: last === firstSurface ? BEFORE_SEARCH : BEFORE_FIELD};
  }
  return {kind: 'empty', hint: BEFORE_SEARCH};
}
