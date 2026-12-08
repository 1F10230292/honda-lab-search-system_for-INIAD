import {useState, type FormEvent} from 'react';
import {Button} from '../ui/Button';
import {Dialog} from '../ui/Dialog';
import {TextInput} from '../ui/TextInput';

type AdminKeyDialogProps = {
  onSave: (key: string) => void;
  onLater: () => void;
};

/** 管理用の API キーを入れる窓（要点づくり・索引づくりで使う）。 */
export function AdminKeyDialog({onSave, onLater}: AdminKeyDialogProps) {
  const [value, setValue] = useState('');
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (value.trim() !== '') onSave(value.trim());
  };
  return (
    <Dialog title="管理用の API キーを入れてください" onClose={onLater}>
      <p className="dialog__text">
        要点の作成と、索引の作成に使います。キーは、このタブを開いている間だけ覚え、ログアウトで忘れます。
      </p>
      <form className="dialog__form" onSubmit={submit}>
        <TextInput
          label="API キー"
          type="password"
          autoComplete="off"
          value={value}
          maxLength={200}
          onChange={event => setValue(event.target.value)}
        />
        <div className="dialog__actions">
          <Button type="submit" variant="primary" disabled={value.trim() === ''}>
            使う
          </Button>
          <Button onClick={onLater}>あとで入れる</Button>
        </div>
      </form>
    </Dialog>
  );
}
