// 「卒論を登録」と、論文ファイルのまとめての登録の入出力。
// backend/app/schemas/intake.py と必ず一致させる。
// 学籍番号と # が入るのは、UrlIssue と MatchTargetView だけ。

export type RowEdit = {
  title: string;
  folder_url: string;
  restricted: boolean;
  abstract: string;
  summary: string;
};

export type IntakeRow = RowEdit & {
  index: number;
  action: 'new' | 'update';
  target_id: string;
  has_paper: boolean;
};

export type UrlIssue = {
  index: number;
  student_id: string;
  csv_no: string;
};

export type SimilarChoice = {
  mark: string;
  title: string;
  old_id: string;
  old_title: string;
  same: boolean;
};

export type CsvInfo = {
  name: string;
  count: number;
  used: string[];
  ignored_count: number;
};

export type StashedFile = {
  key: number;
  name: string;
  size: number;
};

export type JobView = {
  done: boolean;
  stage: string;
  done_files: number;
  total_files: number;
  text: string;
  warn: boolean;
};

export type IntakeView = {
  csv: CsvInfo | null;
  rows: IntakeRow[];
  url_issues: UrlIssue[];
  similar: SimilarChoice[];
  files: StashedFile[];
  job: JobView | null;
};

export type MatchedFile = StashedFile & {
  auto: string | null;
  note: string;
};

export type MatchTarget = {
  key: string;
  title: string;
  csv_no: string;
  student_id: string;
};

export type MatchView = {
  files: MatchedFile[];
  targets: MatchTarget[];
};

/** 預かっているファイルの key → 登録先の key。「登録しない」ファイルは入れない。 */
export type Picks = Record<string, string>;

export type BatchResult = {
  text: string;
  warn: boolean;
};

export type Bucket = 'intake' | 'data';
