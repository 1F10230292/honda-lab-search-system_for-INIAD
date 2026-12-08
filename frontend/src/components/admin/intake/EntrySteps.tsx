import type {Intake} from '../../../hooks/useIntake';
import {FileButton} from '../../ui/FileButton';
import {TextInput} from '../../ui/TextInput';
import {StepButtons} from './StepParts';

/** 1. CSV を選ぶ（F-A22）。 */
export function CsvStep({intake}: {intake: Intake}) {
  const csv = intake.view?.csv ?? null;
  return (
    <section aria-label="CSV を選ぶ">
      <p className="intake__text">
        発表会サイトから保存した CSV を選んでください。タイトル・アブストラクト・フォルダ URL
        など、必要な列だけを使います（氏名の列は使いません）。
      </p>
      <FileButton
        label={csv === null ? 'CSV を選ぶ' : '別の CSV を選ぶ'}
        accept=".csv,text/csv"
        variant={csv === null ? 'primary' : 'plain'}
        disabled={intake.busy}
        onFiles={files => files[0] !== undefined && intake.chooseCsv(files[0])}
      />
      {csv !== null && (
        <>
          <p className="intake__text">
            いま選んでいる CSV：{csv.name}（{csv.count} 件）
          </p>
          <StepButtons busy={intake.busy} onNext={() => intake.goTo('review')} />
        </>
      )}
    </section>
  );
}

/**
 * フォルダ URL が無い・Google ドライブ以外の卒論だけを、先に直す画面（F-A23）。
 * 学籍番号と # を出してよい、決まった場所の 1 つ。
 */
export function UrlFixStep({intake}: {intake: Intake}) {
  const issues = intake.view?.url_issues ?? [];
  const byIndex = new Map(intake.rows.map(row => [row.index, row]));
  return (
    <section aria-label="フォルダ URL を確かめる">
      <p className="admin__alert">
        フォルダ URL が無い、または Google ドライブ以外の URL の卒論が {issues.length}{' '}
        件あります。分かるものは、ここで直してください。直せないものは、そのままで進めます。
      </p>
      <ul className="intake__list">
        {issues.map(issue => {
          const row = byIndex.get(issue.index);
          if (row === undefined) return null;
          return (
            <li key={issue.index} className="intake__row">
              <p className="intake__title">{row.title}</p>
              <p className="intake__meta">
                学籍番号：{issue.student_id || 'なし'}　#：{issue.csv_no || 'なし'}
              </p>
              <TextInput
                label="フォルダ URL"
                value={row.folder_url}
                maxLength={2000}
                placeholder="https://drive.google.com/…"
                onChange={event => intake.change(row.index, {folder_url: event.target.value})}
              />
            </li>
          );
        })}
      </ul>
      <StepButtons
        busy={intake.busy}
        onBack={intake.back}
        onNext={() => intake.saveAndGo('review')}
      />
    </section>
  );
}
