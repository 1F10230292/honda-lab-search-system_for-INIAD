// 学生のアカウントと履歴の入出力。backend/app/schemas/account.py・paper_history.py と必ず一致させる。
import type {ThesisCard} from './askTypes';
import type {Highlight, Mark} from './paperChatTypes';

export type StudentMe = {logged_in: boolean; login_id: string};

export type StudentAccountRequest = {login_id: string; password: string};

export type PasswordChangeRequest = {current: string; new_password: string};

export type ConversationSummary = {id: string; title: string; updated_at: string; turns: number};

export type HistoryTurn = {
  turn_id: string;
  question: string;
  texts: string[];
  cards: ThesisCard[];
  heading: string;
  source: string;
  error: string;
};

export type ConversationDetail = {id: string; turns: HistoryTurn[]};

export type PaperChatSummary = {thesis_id: string; title: string; updated_at: string; turns: number};

export type PaperHistoryTurn = {
  question: string;
  answer: string;
  marks: Record<string, Mark>;
  highlights: Highlight[];
  error: string;
};

export type PaperChatHistory = {thesis_id: string; turns: PaperHistoryTurn[]};

export type AdminUserRow = {id: string; login_id: string; created_at: string; conversations: number};

export type TemporaryPassword = {password: string};
