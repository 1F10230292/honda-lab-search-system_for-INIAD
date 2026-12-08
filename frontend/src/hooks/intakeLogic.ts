import type {IntakeRow, MatchView, Picks, RowEdit} from '../api/intakeTypes';

/** 「卒論を登録」の画面。urls は、内容確認の前に、フォルダ URL を先に直す画面。 */
export type Step = 'csv' | 'urls' | 'review' | 'papers' | 'confirm';

export const STEP_LABELS: {id: Step; label: string}[] = [
  {id: 'csv', label: '1. CSV を選ぶ'},
  {id: 'review', label: '2. 内容を確かめる'},
  {id: 'papers', label: '3. 論文を選ぶ'},
  {id: 'confirm', label: '4. 最終確認'},
];

const ORDER: Step[] = ['csv', 'review', 'papers', 'confirm'];

/** 1 つ前の画面。URL を直す画面は、内容確認と同じ段として扱う。 */
export function previousStep(step: Step): Step {
  if (step === 'urls') return 'csv';
  return ORDER[Math.max(0, ORDER.indexOf(step) - 1)] ?? 'csv';
}

export function stepIndex(step: Step): number {
  return ORDER.indexOf(step === 'urls' ? 'review' : step);
}

export function editOf(row: IntakeRow): RowEdit {
  const {title, folder_url, restricted, abstract, summary} = row;
  return {title, folder_url, restricted, abstract, summary};
}

/** 自動で見つかった登録先を、最初の選択にする。 */
export function autoPicks(match: MatchView): Picks {
  const picks: Picks = {};
  for (const file of match.files) {
    if (file.auto !== null) picks[String(file.key)] = file.auto;
  }
  return picks;
}

/** 2 つ以上のファイルが割り当てられている登録先（このままでは進めない。F-A28）。 */
export function doubledTargets(picks: Picks): Set<string> {
  const seen = new Set<string>();
  const doubled = new Set<string>();
  for (const target of Object.values(picks)) {
    if (seen.has(target)) doubled.add(target);
    seen.add(target);
  }
  return doubled;
}

export type Summary = {added: number; updated: number; restricted: number; papers: number};

/** 最終確認に出す件数（F-A29）。 */
export function summarize(rows: IntakeRow[], picks: Picks): Summary {
  return {
    added: rows.filter(row => row.action === 'new').length,
    updated: rows.filter(row => row.action === 'update').length,
    restricted: rows.filter(row => row.restricted).length,
    papers: Object.keys(picks).length,
  };
}

/** 登録先を選び直す。空の文字は「登録しない」。 */
export function withPick(picks: Picks, key: string, target: string): Picks {
  const rest = Object.fromEntries(Object.entries(picks).filter(([name]) => name !== key));
  return target === '' ? rest : {...rest, [key]: target};
}
