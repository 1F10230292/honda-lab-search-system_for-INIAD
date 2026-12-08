import {useCallback, useEffect, useState} from 'react';
import {draftSummary, fetchPending, sendReview} from '../../api/reviewApi';
import type {ReviewList} from '../../api/reviewTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {Dialog} from '../ui/Dialog';
import {TextArea} from '../ui/TextArea';
import {PendingCard} from './PendingCard';
import {ThesisEditDialog} from './ThesisEditDialog';

type PendingTabProps = {
  apiKey: string;
  /** 承認などで件数が変わったとき（「やること」を読み直すため）。 */
  onChanged: () => void;
};

/** 管理画面の「承認待ち」（F-A50〜F-A52）。 */
export function PendingTab({apiKey, onChanged}: PendingTabProps) {
  const [list, setList] = useState<ReviewList | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [editing, setEditing] = useState<string | null>(null);
  const [rejecting, setRejecting] = useState<string | null>(null);
  const [note, setNote] = useState('');

  const reload = useCallback(async () => {
    try {
      setList(await fetchPending());
    } catch (reason) {
      setError(messageOf(reason));
    }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => void reload(), 0);
    return () => clearTimeout(timer);
  }, [reload]);

  const run = async (work: () => Promise<unknown>) => {
    setBusy(true);
    setError('');
    try {
      await work();
    } catch (reason) {
      setError(messageOf(reason));
    } finally {
      setBusy(false);
      await reload();
      onChanged();
    }
  };
  const reject = () => {
    const id = rejecting;
    setRejecting(null);
    if (id !== null) void run(() => sendReview(id, 'reject', note));
  };

  if (list === null) {
    return <p className="intake__text">{error !== '' ? error : '読み込んでいます…'}</p>;
  }
  return (
    <section aria-label="承認待ち">
      {error !== '' && (
        <p className="message__error" role="alert">
          {error}
        </p>
      )}
      {list.pending.length === 0 && <p className="intake__text">承認待ちの卒論はありません。</p>}
      <div className="pending__list">
        {list.pending.map(thesis => (
          <PendingCard
            key={thesis.id}
            thesis={thesis}
            busy={busy}
            hasKey={apiKey !== ''}
            onApprove={() => void run(() => sendReview(thesis.id, 'approve'))}
            onReject={() => {
              setNote('');
              setRejecting(thesis.id);
            }}
            onEdit={() => setEditing(thesis.id)}
            onDraft={() => void run(() => draftSummary(thesis.id, apiKey))}
          />
        ))}
      </div>
      {list.rejected.length > 0 && (
        <>
          <h2 className="admin__heading build__heading">差し戻した卒論</h2>
          <ul className="intake__list">
            {list.rejected.map(thesis => (
              <li key={thesis.id} className="intake__row">
                <p className="intake__title">
                  {thesis.id}　{thesis.title}
                </p>
                <p className="intake__meta">理由：{thesis.review_note || '（書かれていません）'}</p>
                <Button
                  variant="text"
                  disabled={busy}
                  onClick={() => void run(() => sendReview(thesis.id, 'restore'))}
                >
                  承認待ちに戻す
                </Button>
              </li>
            ))}
          </ul>
        </>
      )}
      {rejecting !== null && (
        <Dialog title={`${rejecting} を差し戻す`} onClose={() => setRejecting(null)}>
          <TextArea
            label="理由"
            rows={3}
            value={note}
            maxLength={1000}
            onChange={event => setNote(event.target.value)}
          />
          <div className="dialog__actions">
            <Button variant="primary" onClick={reject}>
              差し戻す
            </Button>
            <Button onClick={() => setRejecting(null)}>やめる</Button>
          </div>
        </Dialog>
      )}
      {editing !== null && (
        <ThesisEditDialog
          thesisId={editing}
          onClose={() => setEditing(null)}
          onChanged={() => void reload()}
          onDone={() => {
            setEditing(null);
            void run(async () => undefined);
          }}
        />
      )}
    </section>
  );
}
