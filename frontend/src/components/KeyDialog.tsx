import {useState, type FormEvent} from 'react';
import {Button} from './ui/Button';
import {Dialog} from './ui/Dialog';
import {TextInput} from './ui/TextInput';

type KeyDialogProps = {
  canCancel: boolean;
  onSave: (key: string) => void;
  onKeyless: () => void;
  onCancel: () => void;
};

export function KeyDialog({canCancel, onSave, onKeyless, onCancel}: KeyDialogProps) {
  const [value, setValue] = useState('');
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (value.trim() !== '') onSave(value.trim());
  };
  return (
    <Dialog title="API キーを入れてください" onClose={canCancel ? onCancel : undefined}>
      <p className="dialog__text">
        INIAD の AI-MOP のキーを入れると、AI が卒論を探します。キーは、このタブを閉じると消えます。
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
          <Button onClick={onKeyless}>キーなしで使う</Button>
          {canCancel && <Button onClick={onCancel}>やめる</Button>}
        </div>
      </form>
      <p className="dialog__note">キーなしのときは、キーワード検索だけになります。</p>
    </Dialog>
  );
}
