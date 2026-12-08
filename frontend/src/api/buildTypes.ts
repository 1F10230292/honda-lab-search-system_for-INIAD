// 「要点・索引」と「やること」の入出力。backend/app/schemas/build.py と必ず一致させる。

export type BuildKind = 'summaries' | 'index' | 'both';
export type IndexState = 'none' | 'stale' | 'fresh';

export type BuildJobView = {
  kind: BuildKind;
  finished: boolean;
  done: number;
  total: number;
  text: string;
  warn: boolean;
};

export type BuildStatus = {
  no_summary: number;
  approved: number;
  index_state: IndexState;
  indexed: number;
  index_created_at: string;
  job: BuildJobView | null;
};

/** 管理画面のタブ。pending（承認待ち）などは、画面ができたら AdminPage の TABS に足す。 */
export type TodoTab = 'intake' | 'pending' | 'build';

export type TodoItem = {
  tab: TodoTab;
  text: string;
};
