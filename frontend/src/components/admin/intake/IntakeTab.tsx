import {useIntake} from '../../../hooks/useIntake';
import {Button} from '../../ui/Button';
import {CsvStep, UrlFixStep} from './EntrySteps';
import {ConfirmStep, PapersStep} from './FinishSteps';
import {ReviewStep} from './ReviewStep';
import {JobPanel, StepBar} from './StepParts';

/** 管理画面の「卒論を登録」：CSV → 内容確認 → 論文 → 最終確認（F-A20）。 */
export function IntakeTab({apiKey}: {apiKey: string}) {
  const intake = useIntake(apiKey);
  const {view, step} = intake;
  if (view === null) {
    return (
      <p className="intake__text">{intake.error !== '' ? intake.error : '読み込んでいます…'}</p>
    );
  }
  if (view.job !== null) {
    return (
      <section aria-label="卒論を登録">
        <JobPanel job={view.job} busy={intake.busy} onRestart={intake.startOver} />
      </section>
    );
  }
  return (
    <section aria-label="卒論を登録">
      <StepBar step={step} />
      {intake.error !== '' && (
        <p className="message__error" role="alert">
          {intake.error}
        </p>
      )}
      {step === 'csv' && <CsvStep intake={intake} />}
      {step === 'urls' && <UrlFixStep intake={intake} />}
      {step === 'review' && <ReviewStep intake={intake} />}
      {step === 'papers' && <PapersStep intake={intake} />}
      {step === 'confirm' && <ConfirmStep intake={intake} hasKey={apiKey !== ''} />}
      {view.csv !== null && (
        <p className="intake__restart">
          <Button variant="text" disabled={intake.busy} onClick={intake.startOver}>
            最初からやり直す
          </Button>
        </p>
      )}
    </section>
  );
}
