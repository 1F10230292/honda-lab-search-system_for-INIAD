// POST /api/paper_chat の入出力。backend/app/schemas/paper_chat.py と必ず一致させる。

export type ChatLine = {
  role: 'user' | 'assistant';
  text: string;
};

export type PaperChatRequest = {
  conversation_id: string;
  thesis_id: string;
  question: string;
  history: ChatLine[];
};

/** 回答の中の印が指す画像。number は、figure なら図・表の番号（0 から）、page ならページ（1 から）。 */
export type Mark = {
  kind: 'figure' | 'page';
  number: number;
};

export type PaperChatEvent =
  | {type: 'status'; text: string}
  | {type: 'answer'; text: string; marks: Record<string, Mark>}
  | {type: 'error'; message: string}
  | {type: 'done'; turn_id: string};
