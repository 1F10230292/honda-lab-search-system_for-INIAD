// POST /api/ask の入出力。backend/app/schemas/ask.py・thesis.py と必ず一致させる。

export type PublicThesis = {
  id: string;
  title: string;
  summary: string | null;
  project: string | null;
  restricted: boolean;
  paper_url: string | null;
  folder_url: string | null;
  url_note: string;
};

export type ThesisCard = {
  thesis: PublicThesis;
  has_paper: boolean;
};

export type SearchDetail = {
  queries: string[];
  hit_count: number;
  seconds: number;
  answer_mode: string;
  retriever: string;
};

export type ChatTurn = {
  role: 'user' | 'assistant';
  text: string;
  thesis_ids: string[];
};

export type AskRequest = {
  conversation_id: string;
  message: string;
  history: ChatTurn[];
};

export type AskEvent =
  | {type: 'status'; text: string}
  | {type: 'text'; text: string}
  | {type: 'cards'; cards: ThesisCard[]; question: string; source: string}
  | {type: 'error'; message: string}
  | {type: 'done'; turn_id: string; detail: SearchDetail | null};

export type ConfigResponse = {
  examples: string[];
  stored_key_available: boolean;
};

export type EventKind = 'good' | 'bad' | 'read' | 'download' | 'chat';

export type EventRequest = {
  turn_id: string;
  conversation_id: string;
  kind: EventKind;
  thesis_id?: string;
  card_position?: number;
};
