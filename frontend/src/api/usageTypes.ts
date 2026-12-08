// 「利用状況」の入出力。backend/app/schemas/usage.py と必ず一致させる。

export type ConditionRow = {
  label: string;
  version: string;
  answer_mode: string;
  retriever: string;
  turns: number;
  errors: number;
  no_hit: number;
  with_text: number;
  good: number;
  bad: number;
  reads: number;
  downloads: number;
  chats: number;
  median_seconds: number;
  tokens: number;
};

export type RecentQuestion = {
  time: string;
  question: string;
  answer_mode: string;
  shown: number;
  error: boolean;
};

export type UsageView = {
  turns: number;
  tokens: number;
  errors: number;
  paper_chats: number;
  by_mode: Record<string, number>;
  no_hit_questions: string[];
  recent: RecentQuestion[];
  conditions: ConditionRow[];
  label: string;
};
