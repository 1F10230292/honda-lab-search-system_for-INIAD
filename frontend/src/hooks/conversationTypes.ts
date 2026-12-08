import type {SearchDetail, ThesisCard} from '../api/askTypes';

export type UserItem = {id: string; role: 'user'; text: string};

export type AssistantItem = {
  id: string;
  role: 'assistant';
  status: string;
  texts: string[];
  cards: ThesisCard[];
  /** 一覧の見出しに使う。探した言葉と、「あなたの質問」 */
  question: string;
  source: string;
  error: string;
  turnId: string;
  detail: SearchDetail | null;
  done: boolean;
};

export type ChatItem = UserItem | AssistantItem;

export function newId(): string {
  // crypto.randomUUID は http（暗号化なし）の画面では使えないので、こちらで作る
  const bytes = crypto.getRandomValues(new Uint8Array(12));
  return Array.from(bytes, byte => byte.toString(16).padStart(2, '0')).join('');
}

export function emptyAssistant(): AssistantItem {
  return {
    id: newId(),
    role: 'assistant',
    status: '',
    texts: [],
    cards: [],
    question: '',
    source: '',
    error: '',
    turnId: '',
    detail: null,
    done: false,
  };
}
