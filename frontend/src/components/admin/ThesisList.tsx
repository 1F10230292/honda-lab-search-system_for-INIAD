import type {AdminThesis} from '../../api/adminDataTypes';
import {STATUS_LABEL} from '../../hooks/thesisFilter';
import {Checkbox} from '../ui/Checkbox';

type ThesisListProps = {
  theses: AdminThesis[];
  selected: ReadonlySet<string>;
  onToggle: (id: string) => void;
  onOpen: (id: string) => void;
};

/** 気をつけることを、短い言葉で並べる。 */
function notesOf(thesis: AdminThesis): string {
  const notes: string[] = [STATUS_LABEL[thesis.status]];
  if (thesis.restricted) notes.push('先生に確認が必要');
  if (thesis.summary.trim() === '') notes.push('要点なし');
  if (thesis.paper === null) notes.push('論文ファイルなし');
  else if (thesis.paper.needs_reupload) notes.push('論文ファイルの登録し直しが必要');
  return notes.join('・');
}

export function ThesisList({theses, selected, onToggle, onOpen}: ThesisListProps) {
  if (theses.length === 0)
    return <p className="thesis-list__empty">当てはまる卒論はありません。</p>;
  return (
    <ul className="thesis-list">
      {theses.map(thesis => (
        <li key={thesis.id} className="thesis-list__row">
          <Checkbox
            label={`${thesis.id} を選ぶ`}
            hideLabel
            checked={selected.has(thesis.id)}
            onChange={() => onToggle(thesis.id)}
          />
          <button type="button" className="thesis-list__open" onClick={() => onOpen(thesis.id)}>
            <span className="thesis-list__id">{thesis.id}</span>
            <span className="thesis-list__title">{thesis.title}</span>
            <span className="thesis-list__notes">{notesOf(thesis)}</span>
          </button>
        </li>
      ))}
    </ul>
  );
}
