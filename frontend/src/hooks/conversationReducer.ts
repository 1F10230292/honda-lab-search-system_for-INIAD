import type {AskEvent, ChatTurn} from '../api/askTypes';
import type {AssistantItem, ChatItem} from './conversationTypes';

const MAX_HISTORY = 20;
const MAX_TEXT = 2000;

/** 届いたイベント 1 つを、いま答えている途中の発言に反映する。 */
export function applyEvent(item: AssistantItem, event: AskEvent, surfaceIds: string[]): AssistantItem {
  switch (event.type) {
    case 'status':
      return {...item, status: event.text};
    case 'text':
      return {...item, status: '', texts: [...item.texts, event.text]};
    case 'a2ui':
      return {...item, status: '', surfaceIds: [...item.surfaceIds, ...surfaceIds]};
    case 'cards':
      return {...item, status: '', cards: event.cards, question: event.question, source: event.source};
    case 'error':
      return {...item, status: '', error: event.message};
    case 'done':
      return {...item, status: '', turnId: event.turn_id, detail: event.detail, done: true};
  }
}

export function replaceItem(items: ChatItem[], next: AssistantItem): ChatItem[] {
  return items.map(item => (item.id === next.id ? next : item));
}

/** これまでの会話を、サーバーに送る形にする（続きの質問に答えられるようにするため）。 */
export function toHistory(items: ChatItem[]): ChatTurn[] {
  const turns = items.map<ChatTurn>(item =>
    item.role === 'user'
      ? {role: 'user', text: item.text.slice(0, MAX_TEXT), thesis_ids: []}
      : {
          role: 'assistant',
          text: item.texts.join(' ').slice(0, MAX_TEXT),
          thesis_ids: item.cards.map(card => card.thesis.id).slice(0, 30),
        },
  );
  return turns.filter(turn => turn.text !== '' || turn.thesis_ids.length > 0).slice(-MAX_HISTORY);
}
