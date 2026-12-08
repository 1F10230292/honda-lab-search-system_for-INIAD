// 管理画面の「データ」の入出力。backend/app/schemas/admin_data.py と必ず一致させる。
// ここの形には、学籍番号と # が入らない。

export type ThesisStatus = 'approved' | 'pending' | 'rejected';

export type AdminPaper = {
  size: number;
  updated: string;
  needs_reupload: boolean;
  pages: number | null;
};

export type AdminThesis = {
  id: string;
  title: string;
  title_en: string;
  abstract: string;
  summary: string;
  project: string;
  folder_url: string;
  paper_url: string;
  restricted: boolean;
  status: ThesisStatus;
  updated_at: string;
  paper: AdminPaper | null;
};

export type Overview = {
  searchable: number;
  with_abstract: number;
  with_summary: number;
  with_url: number;
  pending: number;
  rejected: number;
  orphan_papers: string[];
};

export type ThesisEdit = {
  title: string;
  project: string;
  folder_url: string;
  paper_url: string;
  restricted: boolean;
  abstract: string;
  summary: string;
};

export type DeleteResult = {
  deleted: number;
  files_left: string[];
};

export type PaperSaved = {
  pages: number;
};
