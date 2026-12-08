import type {PendingThesis} from '../../api/reviewTypes';
import {Button} from '../ui/Button';
import {Card} from '../ui/Card';

type PendingCardProps = {
  thesis: PendingThesis;
  busy: boolean;
  hasKey: boolean;
  onApprove: () => void;
  onReject: () => void;
  onEdit: () => void;
  onDraft: () => void;
};

/** 承認待ちの卒論 1 件：内容、自動チェックの結果、操作（F-A50・F-A51）。 */
export function PendingCard({
  thesis,
  busy,
  hasKey,
  onApprove,
  onReject,
  onEdit,
  onDraft,
}: PendingCardProps) {
  return (
    <Card className="pending">
      <h3 className="pending__title">
        {thesis.id}　{thesis.title}
      </h3>
      <p className="intake__meta">
        学籍番号：{thesis.student_id || 'なし'}　#：{thesis.csv_no || 'なし'}
        {thesis.restricted && '　先生に確認が必要'}
      </p>
      {thesis.checks.length > 0 && (
        <ul className="pending__checks" aria-label="確かめてほしいこと">
          {thesis.checks.map(check => (
            <li key={check}>{check}</li>
          ))}
        </ul>
      )}
      <dl className="pending__body">
        <dt>要点</dt>
        <dd>{thesis.summary || '（なし）'}</dd>
        <dt>フォルダ URL</dt>
        <dd className="pending__url">{thesis.folder_url || '（なし）'}</dd>
        <dt>アブストラクト</dt>
        <dd>{thesis.abstract || '（なし）'}</dd>
      </dl>
      <div className="dialog__actions">
        <Button variant="primary" disabled={busy} onClick={onApprove}>
          承認する
        </Button>
        <Button disabled={busy} onClick={onReject}>
          差し戻す
        </Button>
        <Button disabled={busy} onClick={onEdit}>
          修正する
        </Button>
        <Button disabled={busy || !hasKey || thesis.abstract === ''} onClick={onDraft}>
          要点の下書きを作る
        </Button>
      </div>
    </Card>
  );
}
