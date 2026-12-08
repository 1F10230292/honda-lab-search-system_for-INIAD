import {useRef, type ChangeEvent} from 'react';
import type {AdminThesis} from '../../api/adminDataTypes';
import {sizeText} from '../../hooks/thesisFilter';
import {Button} from '../ui/Button';

const MAX_BYTES = 100 * 1024 * 1024;

type PaperSectionProps = {
  thesis: AdminThesis;
  busy: boolean;
  onUpload: (file: File) => void;
  onDelete: () => void;
  onError: (message: string) => void;
};

/** 論文ファイルの状態と、登録・差し替え・削除（F-A45）。 */
export function PaperSection({thesis, busy, onUpload, onDelete, onError}: PaperSectionProps) {
  const input = useRef<HTMLInputElement>(null);
  const {paper} = thesis;
  const choose = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    if (file === undefined) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) onError('PDF のファイルを選んでください。');
    else if (file.size > MAX_BYTES) onError('ファイルが大きすぎます（100 MB まで）。');
    else onUpload(file);
  };
  return (
    <section className="paper-section" aria-label="論文ファイル">
      <h3 className="paper-section__title">論文ファイル</h3>
      {paper === null ? (
        <p className="paper-section__state">まだ登録されていません。</p>
      ) : (
        <p className="paper-section__state">
          {paper.pages !== null && `${paper.pages} ページ・`}
          {sizeText(paper.size)}・{paper.updated} に登録
          {paper.needs_reupload &&
            '（別の卒論のファイルの疑いがあるため、学生には出していません。登録し直してください）'}
        </p>
      )}
      <input
        ref={input}
        type="file"
        accept="application/pdf,.pdf"
        className="visually-hidden"
        tabIndex={-1}
        onChange={choose}
      />
      <div className="dialog__actions">
        <Button disabled={busy} onClick={() => input.current?.click()}>
          {paper === null ? 'PDF を登録' : 'PDF を差し替え'}
        </Button>
        {paper !== null && (
          <Button variant="text" disabled={busy} onClick={onDelete}>
            論文ファイルを削除
          </Button>
        )}
      </div>
    </section>
  );
}
