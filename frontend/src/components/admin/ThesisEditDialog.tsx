import {useCallback, useEffect, useState} from 'react';
import {
  deletePaper,
  deleteTheses,
  editThesis,
  fetchThesis,
  unpublishThesis,
  uploadPaper,
} from '../../api/adminDataApi';
import type {AdminThesis} from '../../api/adminDataTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {Dialog} from '../ui/Dialog';
import {ConfirmDialog, type Confirmation} from './ConfirmDialog';
import {PaperSection} from './PaperSection';
import {ThesisEditForm} from './ThesisEditForm';

type ThesisEditDialogProps = {
  thesisId: string;
  onClose: () => void;
  /** 終わって窓を閉じるとき。知らせの文を渡す。 */
  onDone: (notice: string) => void;
  /** 窓を開いたまま、一覧だけ読み直してほしいとき。 */
  onChanged: () => void;
};

/** 卒論 1 件を直す窓：内容、論文ファイル、検索から外す、削除。 */
export function ThesisEditDialog({thesisId, onClose, onDone, onChanged}: ThesisEditDialogProps) {
  const [thesis, setThesis] = useState<AdminThesis | null>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null);

  const load = useCallback(async () => {
    try {
      setThesis(await fetchThesis(thesisId));
    } catch (reason) {
      setError(messageOf(reason));
    }
  }, [thesisId]);
  useEffect(() => {
    const timer = setTimeout(() => void load(), 0);
    return () => clearTimeout(timer);
  }, [load]);

  /** 操作を 1 つ行う。done を渡したら、終わったあと窓を閉じる。 */
  const act = async (work: () => Promise<unknown>, done?: string) => {
    setConfirmation(null);
    setBusy(true);
    setError('');
    try {
      await work();
      if (done !== undefined) return onDone(done);
      await load();
      onChanged();
    } catch (reason) {
      setError(messageOf(reason));
    } finally {
      setBusy(false);
    }
  };
  const askDelete = () =>
    setConfirmation({
      title: 'この卒論を削除しますか',
      text: `${thesisId} を削除します。論文ファイルも一緒に消えます。元に戻せません。`,
      label: '削除する',
      work: () => void act(() => deleteTheses([thesisId]), '削除しました。'),
    });
  const askDeletePaper = () =>
    setConfirmation({
      title: '論文ファイルを削除しますか',
      text: `${thesisId} の論文ファイルを消します。元に戻せません。`,
      label: '削除する',
      work: () => void act(() => deletePaper(thesisId)),
    });

  return (
    <Dialog title={`${thesisId} を直す`} className="dialog--wide" onClose={onClose}>
      {error !== '' && (
        <p className="message__error" role="alert">
          {error}
        </p>
      )}
      {thesis === null ? (
        error === '' && <p className="dialog__text">読み込んでいます…</p>
      ) : (
        <>
          <ThesisEditForm
            key={thesis.updated_at}
            thesis={thesis}
            onSave={changes => void act(() => editThesis(thesisId, changes), '保存しました。')}
          />
          <PaperSection
            thesis={thesis}
            busy={busy}
            onUpload={file => void act(() => uploadPaper(thesisId, file))}
            onDelete={askDeletePaper}
            onError={setError}
          />
          <div className="dialog__actions edit-dialog__danger">
            {thesis.status === 'approved' && (
              <Button
                variant="text"
                disabled={busy}
                onClick={() =>
                  void act(
                    () => unpublishThesis(thesisId),
                    '検索から外しました（承認待ちに戻しました）。',
                  )
                }
              >
                検索から外す
              </Button>
            )}
            <Button variant="text" disabled={busy} onClick={askDelete}>
              卒論を削除
            </Button>
          </div>
        </>
      )}
      <div className="dialog__actions">
        <Button onClick={onClose}>閉じる</Button>
      </div>
      {confirmation !== null && (
        <ConfirmDialog confirmation={confirmation} onCancel={() => setConfirmation(null)} />
      )}
    </Dialog>
  );
}
