import type {AssistantItem, ChatItem} from './conversationTypes';

export type ResultsView =
  | {kind: 'empty'; hint: string}
  | {kind: 'cards'; item: AssistantItem};

const BEFORE_SEARCH = '質問を送ると、ここに論文が表示されます';

const hasCards = (item: ChatItem): item is AssistantItem => item.role === 'assistant' && item.cards.length > 0;

/**
 * 一覧の側に何を出すかを決める。
 * 利用者が前の発言を選んでいれば、そのときの論文。選んでいなければ、いちばん新しい「カードを出した発言」。
 */
export function pickResults(items: ChatItem[], pickedId: string | null = null): ResultsView {
  const withCards = items.filter(hasCards);
  const shown = withCards.find(item => item.id === pickedId) ?? withCards.at(-1);
  return shown === undefined ? {kind: 'empty', hint: BEFORE_SEARCH} : {kind: 'cards', item: shown};
}

/**
 * 発言を押したときに、一覧に出す回答。{押した発言の id: 論文を出した回答の id}。
 * 質問は、その次の回答に結び付ける。論文を出していない回答（文章だけ・途中）は、押せない。
 */
export function resultTargets(items: ChatItem[]): Record<string, string> {
  const targets: Record<string, string> = {};
  items.forEach((item, index) => {
    const answer = item.role === 'user' ? items[index + 1] : item;
    if (answer !== undefined && hasCards(answer) && answer.done) targets[item.id] = answer.id;
  });
  return targets;
}
