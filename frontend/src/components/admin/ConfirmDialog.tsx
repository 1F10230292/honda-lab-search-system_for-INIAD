import {Button} from '../ui/Button';
import {Dialog} from '../ui/Dialog';

export type Confirmation = {
  title: string;
  text: string;
  /** 実行するボタンの文字（「削除する」など）。 */
  label: string;
  work: () => void;
};

type ConfirmDialogProps = {
  confirmation: Confirmation;
  onCancel: () => void;
};

/** 元に戻せない操作の前に出す、確認の窓。最初にフォーカスが当たるのは「やめる」。 */
export function ConfirmDialog({confirmation, onCancel}: ConfirmDialogProps) {
  return (
    <Dialog title={confirmation.title} onClose={onCancel}>
      <p className="dialog__text">{confirmation.text}</p>
      <div className="dialog__actions">
        <Button autoFocus onClick={onCancel}>
          やめる
        </Button>
        <Button variant="primary" onClick={confirmation.work}>
          {confirmation.label}
        </Button>
      </div>
    </Dialog>
  );
}
