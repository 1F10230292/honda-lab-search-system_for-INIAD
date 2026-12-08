// 「承認待ち」の入出力。backend/app/schemas/review.py と必ず一致させる。
// 承認待ちは、学籍番号と # を出してよい、決まった 3 か所の 1 つ。

export type PendingThesis = {
  id: string;
  title: string;
  abstract: string;
  summary: string;
  project: string;
  folder_url: string;
  paper_url: string;
  restricted: boolean;
  student_id: string;
  csv_no: string;
  checks: string[];
};

export type RejectedThesis = {
  id: string;
  title: string;
  review_note: string;
};

export type ReviewList = {
  pending: PendingThesis[];
  rejected: RejectedThesis[];
};

export type ReviewAction = 'approve' | 'reject' | 'restore';
