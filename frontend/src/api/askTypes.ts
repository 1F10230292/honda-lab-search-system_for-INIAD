// POST /api/ask の入出力。backend/app/schemas/ask.py・thesis.py・a2ui.py と必ず一致させる。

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
  headline: string;
  tags: string[];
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

export type ClientAction = {
  name: string;
  surfaceId: string;
  context: Record<string, unknown>;
};

export type AskRequest = {
  conversation_id: string;
  kind: 'start' | 'message' | 'action';
  message?: string;
  action?: ClientAction;
  history: ChatTurn[];
};

/** A2UI v1.0 のメッセージ。中身は @a2ui/web_core が確かめるので、ここでは形を決めない。 */
export type A2uiMessage = Record<string, unknown>;

export type AskEvent =
  | {type: 'status'; text: string}
  | {type: 'text'; text: string}
  | {type: 'a2ui'; messages: A2uiMessage[]}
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
