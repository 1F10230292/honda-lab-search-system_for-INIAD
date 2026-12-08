import {useState} from 'react';
import type {IntakeRow, RowEdit, SimilarChoice} from '../../../api/intakeTypes';
import type {Intake} from '../../../hooks/useIntake';
import {Button} from '../../ui/Button';
import {Checkbox} from '../../ui/Checkbox';
import {TextArea} from '../../ui/TextArea';
import {TextInput} from '../../ui/TextInput';
import {StepButtons} from './StepParts';

type ReviewRowProps = {
  row: IntakeRow;
  onChange: (changes: Partial<RowEdit>) => void;
};

/** 卒論 1 件の内容（F-A24）。アブストラクトと要点は、開いたときだけ出す。 */
function ReviewRow({row, onChange}: ReviewRowProps) {
  const [open, setOpen] = useState(false);
  return (
    <li className="intake__row">
      <p className="intake__meta">
        No.{row.index + 1}　{row.action === 'new' ? '新規' : `更新（${row.target_id}）`}
        {row.has_paper && '　論文ファイルあり'}
      </p>
      <TextInput
        label="タイトル"
        value={row.title}
        maxLength={500}
        onChange={e => onChange({title: e.target.value})}
      />
      <TextInput
        label="フォルダ URL"
        value={row.folder_url}
        maxLength={2000}
        onChange={e => onChange({folder_url: e.target.value})}
      />
      <Checkbox
        label="先生に確認が必要（学生には、リンクと論文を出さない）"
        checked={row.restricted}
        onChange={e => onChange({restricted: e.target.checked})}
      />
      <Button variant="text" aria-expanded={open} onClick={() => setOpen(!open)}>
        {open ? 'アブストラクトと要点を閉じる' : 'アブストラクトと要点を直す'}
      </Button>
      {open && (
        <>
          <TextArea
            label="要点（空のままなら、あとで自動で作れます）"
            rows={3}
            value={row.summary}
            maxLength={20000}
            onChange={e => onChange({summary: e.target.value})}
          />
          <TextArea
            label="アブストラクト"
            rows={6}
            value={row.abstract}
            maxLength={20000}
            onChange={e => onChange({abstract: e.target.value})}
          />
        </>
      )}
    </li>
  );
}

type SimilarListProps = {
  choices: SimilarChoice[];
  busy: boolean;
  onChoose: (mark: string, same: boolean) => void;
};

/** タイトルが似ているだけの卒論を、同じ卒論か別の卒論か選ぶ（F-A25）。 */
function SimilarList({choices, busy, onChoose}: SimilarListProps) {
  if (choices.length === 0) return null;
  return (
    <div className="admin__alert">
      <p className="intake__text">
        登録済みの卒論と、タイトルが似ているものがあります。どちらかを選んでください。
      </p>
      {choices.map(choice => (
        <div key={choice.mark} className="intake__similar">
          <span>
            「{choice.title}」と、登録済みの {choice.old_id}「{choice.old_title}」
          </span>
          <span className="data-tools__filters" role="group" aria-label={`${choice.title} の扱い`}>
            <Button
              aria-pressed={choice.same}
              disabled={busy}
              onClick={() => onChoose(choice.mark, true)}
            >
              同じ卒論（更新）
            </Button>
            <Button
              aria-pressed={!choice.same}
              disabled={busy}
              onClick={() => onChoose(choice.mark, false)}
            >
              別の卒論（新規）
            </Button>
          </span>
        </div>
      ))}
    </div>
  );
}

/** 2. 内容を確かめる。 */
export function ReviewStep({intake}: {intake: Intake}) {
  const empty = intake.rows.some(row => row.title.trim() === '');
  return (
    <section aria-label="内容を確かめる">
      <p className="intake__text">
        {intake.rows.length} 件あります。必要なら直してください。まだ、どこにも登録されません。
      </p>
      <SimilarList
        choices={intake.view?.similar ?? []}
        busy={intake.busy}
        onChoose={intake.toggleSimilar}
      />
      <ul className="intake__list">
        {intake.rows.map(row => (
          <ReviewRow
            key={row.index}
            row={row}
            onChange={changes => intake.change(row.index, changes)}
          />
        ))}
      </ul>
      {empty && <p className="message__error">タイトルが空の卒論があります。</p>}
      <StepButtons
        busy={intake.busy}
        onBack={intake.back}
        nextDisabled={empty}
        onNext={() => intake.saveAndGo('papers')}
      />
    </section>
  );
}
