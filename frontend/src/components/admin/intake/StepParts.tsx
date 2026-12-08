import type {ReactNode} from 'react';
import type {JobView} from '../../../api/intakeTypes';
import {STEP_LABELS, stepIndex, type Step} from '../../../hooks/intakeLogic';
import {Button} from '../../ui/Button';

/** いま、4 つの作業のどこにいるか。 */
export function StepBar({step}: {step: Step}) {
  const current = stepIndex(step);
  return (
    <ol className="steps">
      {STEP_LABELS.map((item, index) => (
        <li
          key={item.id}
          className="steps__item"
          aria-current={index === current ? 'step' : undefined}
        >
          {item.label}
        </li>
      ))}
    </ol>
  );
}

type StepButtonsProps = {
  busy: boolean;
  onBack?: () => void;
  onNext: () => void;
  nextLabel?: string;
  nextDisabled?: boolean;
  children?: ReactNode;
};

/** 画面の下の「前の作業に戻る」と「次へ」。 */
export function StepButtons({
  busy,
  onBack,
  onNext,
  nextLabel = '次へ',
  nextDisabled = false,
  children,
}: StepButtonsProps) {
  return (
    <div className="steps__buttons">
      {onBack !== undefined && (
        <Button disabled={busy} onClick={onBack}>
          前の作業に戻る
        </Button>
      )}
      {children}
      <Button variant="primary" disabled={busy || nextDisabled} onClick={onNext}>
        {nextLabel}
      </Button>
    </div>
  );
}

/** 公開の進み具合と、終わったあとの結果（F-A30）。 */
export function JobPanel({
  job,
  busy,
  onRestart,
}: {
  job: JobView;
  busy: boolean;
  onRestart: () => void;
}) {
  if (!job.done) {
    return (
      <div className="job" role="status">
        <p className="job__stage">{job.stage}…</p>
        {job.total_files > 0 && (
          <p className="job__count">
            論文ファイル {job.done_files} / {job.total_files}
          </p>
        )}
        <p className="job__note">この画面を閉じても、最後まで進みます。</p>
      </div>
    );
  }
  return (
    <div className="job">
      <p className={job.warn ? 'job__result job__result--warn' : 'job__result'} role="status">
        {job.text}
      </p>
      <Button disabled={busy} onClick={onRestart}>
        続けて、別の CSV を登録する
      </Button>
    </div>
  );
}
