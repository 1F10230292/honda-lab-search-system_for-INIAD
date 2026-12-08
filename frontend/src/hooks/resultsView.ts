import type {AssistantItem, ChatItem} from './conversationTypes';

export type ResultsView =
  | {kind: 'empty'; hint: string}
  | {kind: 'cards'; item: AssistantItem};

const BEFORE_SEARCH = '質問を送ると、ここに論文が表示されます';

/** 一覧の側に何を出すかを決める。いちばん新しい「カードを出した発言」を出す。 */
export function pickResults(items: ChatItem[]): ResultsView {
  const shown = items
    .filter((item): item is AssistantItem => item.role === 'assistant' && item.cards.length > 0)
    .at(-1);
  return shown === undefined ? {kind: 'empty', hint: BEFORE_SEARCH} : {kind: 'cards', item: shown};
}
