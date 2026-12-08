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

/**
 * 論文の上に引くマーカー。boxes は、ページに対する割合（左, 上, 右, 下）。
 * quote は根拠の文、figure は図・表。page は場所が分からないもので、ページごと目立たせる。
 */
export type Highlight = {
  kind: 'quote' | 'figure' | 'page';
  label: string;
  page: number;
  boxes: [number, number, number, number][];
};

export type PaperChatEvent =
  | {type: 'status'; text: string}
  | {type: 'answer'; text: string; marks: Record<string, Mark>; highlights: Highlight[]}
  | {type: 'error'; message: string}
  | {type: 'done'; turn_id: string};
