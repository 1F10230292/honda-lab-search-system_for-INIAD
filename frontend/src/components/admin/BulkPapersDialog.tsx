import {useState} from 'react';
import {clearStash, matchBatch, saveBatch, stashFile} from '../../api/intakeApi';
import type {MatchView, Picks} from '../../api/intakeTypes';
import {autoPicks, doubledTargets, withPick} from '../../hooks/intakeLogic';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {Dialog} from '../ui/Dialog';
import {FileButton} from '../ui/FileButton';
import {MatchList} from './MatchList';

type BulkPapersDialogProps = {
  onClose: () => void;
  /** 登録が終わったとき。結果の文を渡す。 */
  onDone: (text: string) => void;
};

/** 論文ファイル（PDF）を、まとめて選んで登録する窓（F-A43）。 */
export function BulkPapersDialog({onClose, onDone}: BulkPapersDialogProps) {
  const [match, setMatch] = useState<MatchView | null>(null);
  const [picks, setPicks] = useState<Picks>({});
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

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
  const add = (files: File[]) =>
    run(async () => {
      try {
        for (const file of files) await stashFile('data', file);
      } finally {
        const next = await matchBatch();
        setMatch(next);
        setPicks(autoPicks(next));
      }
    });
  const close = () => {
    void clearStash('data').catch(() => undefined);
    onClose();
  };
  const pick = (key: string, target: string) => setPicks(current => withPick(current, key, target));
  const count = Object.keys(picks).length;
  const blocked = count === 0 || doubledTargets(picks).size > 0;

  return (
    <Dialog title="論文ファイルをまとめて登録" className="dialog--wide" onClose={close}>
      <p className="dialog__text">
        PDF をまとめて選んでください。名前が # と同じ卒論を、登録先として自動で選びます。
      </p>
      <FileButton
        label="PDF を選ぶ"
        accept="application/pdf,.pdf"
        multiple
        disabled={busy}
        onFiles={files => void add(files)}
      />
      {busy && <p className="dialog__text">読み込んでいます…</p>}
      {error !== '' && (
        <p className="message__error" role="alert">
          {error}
        </p>
      )}
      {match !== null && match.files.length > 0 && (
        <MatchList match={match} picks={picks} onPick={pick} />
      )}
      <div className="dialog__actions">
        <Button
          variant="primary"
          disabled={busy || blocked}
          onClick={() => void run(async () => onDone((await saveBatch(picks)).text))}
        >
          {count} 件を登録する
        </Button>
        <Button disabled={busy} onClick={close}>
          やめる
        </Button>
      </div>
    </Dialog>
  );
}
