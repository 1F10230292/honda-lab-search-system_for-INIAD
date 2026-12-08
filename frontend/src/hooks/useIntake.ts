import {useCallback, useEffect, useState} from 'react';
import {
  clearStash,
  fetchIntake,
  matchIntake,
  publishIntake,
  resetIntake,
  sendCsv,
  sendEdits,
  sendSimilar,
  stashFile,
} from '../api/intakeApi';
import type {IntakeRow, IntakeView, MatchView, Picks, RowEdit} from '../api/intakeTypes';
import {autoPicks, editOf, previousStep, withPick, type Step} from './intakeLogic';
import {messageOf} from './useAdminData';

/** 「卒論を登録」の進行。直している内容は画面が持ち、次へ進むときにサーバーへ送る。 */
export function useIntake(apiKey: string) {
  const [step, setStep] = useState<Step>('csv');
  const [view, setView] = useState<IntakeView | null>(null);
  const [rows, setRows] = useState<IntakeRow[]>([]);
  const [match, setMatch] = useState<MatchView | null>(null);
  const [picks, setPicks] = useState<Picks>({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const accept = useCallback((next: IntakeView) => {
    setView(next);
    setRows(next.rows);
  }, []);
  const run = async (work: () => Promise<void>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (reason) {
      setError(messageOf(reason));
    } finally {
      setBusy(false);
    }
  };
  const rematch = async () => {
    const next = await matchIntake();
    setMatch(next);
    setPicks(autoPicks(next));
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      fetchIntake()
        .then(next => {
          accept(next);
          // 途中まで進めていたら、内容確認から続ける
          if (next.csv !== null) setStep('review');
        })
        .catch((reason: unknown) => setError(messageOf(reason)));
    }, 0);
    return () => clearTimeout(timer);
  }, [accept]);

  // 公開の処理が動いている間は、進み具合を読み直す（画面を閉じても、処理は最後まで進む）
  const running = view?.job != null && !view.job.done;
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => {
      fetchIntake()
        .then(setView)
        .catch(() => undefined);
    }, 1000);
    return () => clearInterval(timer);
  }, [running]);

  const chooseCsv = (file: File) =>
    run(async () => {
      const next = await sendCsv(file);
      await clearStash('intake');
      accept(next);
      setMatch(null);
      setPicks({});
      setStep(next.url_issues.length > 0 ? 'urls' : 'review');
    });
  const saveAndGo = (next: Step) =>
    run(async () => {
      accept(await sendEdits(rows.map(editOf)));
      if (next === 'papers' && (view?.files.length ?? 0) > 0) await rematch();
      setStep(next);
    });
  const toggleSimilar = (mark: string, same: boolean) =>
    run(async () => {
      await sendEdits(rows.map(editOf));
      accept(await sendSimilar(mark, same));
    });
  const addPapers = (files: File[]) =>
    run(async () => {
      try {
        for (const file of files) await stashFile('intake', file);
      } finally {
        await rematch();
        setView(await fetchIntake());
      }
    });
  const clearPapers = () =>
    run(async () => {
      await clearStash('intake');
      setMatch(null);
      setPicks({});
      setView(await fetchIntake());
    });
  const publish = (buildAfter: boolean) =>
    run(async () => {
      const job = await publishIntake(picks, buildAfter, apiKey);
      setView(current => (current === null ? current : {...current, job}));
    });
  const startOver = () =>
    run(async () => {
      await resetIntake();
      accept(await fetchIntake());
      setMatch(null);
      setPicks({});
      setStep('csv');
    });

  return {
    step,
    view,
    rows,
    match,
    picks,
    error,
    busy,
    change: (index: number, changes: Partial<RowEdit>) =>
      setRows(current => current.map(row => (row.index === index ? {...row, ...changes} : row))),
    pick: (key: string, target: string) => setPicks(current => withPick(current, key, target)),
    back: () => setStep(previousStep(step)),
    goTo: setStep,
    chooseCsv: (file: File) => void chooseCsv(file),
    saveAndGo: (next: Step) => void saveAndGo(next),
    toggleSimilar: (mark: string, same: boolean) => void toggleSimilar(mark, same),
    addPapers: (files: File[]) => void addPapers(files),
    clearPapers: () => void clearPapers(),
    publish: (buildAfter: boolean) => void publish(buildAfter),
    startOver: () => void startOver(),
  };
}

export type Intake = ReturnType<typeof useIntake>;
