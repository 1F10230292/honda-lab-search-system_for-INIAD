import type {AdminThesis, ThesisStatus} from '../api/adminDataTypes';

/** 一覧の絞り込み。すべて／検索に出る／要点が無い／論文ファイルが無い／承認待ち・差し戻し。 */
export type ListFilter = 'all' | 'approved' | 'no_summary' | 'no_paper' | 'waiting';

export const FILTERS: {id: ListFilter; label: string}[] = [
  {id: 'all', label: 'すべて'},
  {id: 'approved', label: '検索に出る'},
  {id: 'no_summary', label: '要点なし'},
  {id: 'no_paper', label: '論文ファイルなし'},
  {id: 'waiting', label: '承認待ち・差し戻し'},
];

export const STATUS_LABEL: Record<ThesisStatus, string> = {
  approved: '検索に出る',
  pending: '承認待ち',
  rejected: '差し戻し',
};

function passes(thesis: AdminThesis, filter: ListFilter): boolean {
  if (filter === 'approved') return thesis.status === 'approved';
  if (filter === 'waiting') return thesis.status !== 'approved';
  if (filter === 'no_summary') return thesis.summary.trim() === '';
  if (filter === 'no_paper') return thesis.paper === null;
  return true;
}

/** タイトル・番号・関連プロジェクトのどれかに、入れた言葉がすべて入っている卒論だけを残す。 */
export function filterTheses(
  theses: AdminThesis[],
  filter: ListFilter,
  text: string,
): AdminThesis[] {
  const words = text.toLowerCase().split(/\s+/).filter(Boolean);
  return theses.filter(thesis => {
    if (!passes(thesis, filter)) return false;
    const target =
      `${thesis.id} ${thesis.title} ${thesis.title_en} ${thesis.project}`.toLowerCase();
    return words.every(word => target.includes(word));
  });
}

/** ファイルの大きさを、読みやすい形にする。 */
export function sizeText(bytes: number): string {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
}
