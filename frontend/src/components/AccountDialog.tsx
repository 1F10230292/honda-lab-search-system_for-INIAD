import {useState, type FormEvent} from 'react';
import {changePassword} from '../api/accountApi';
import {Button} from './ui/Button';
import {Dialog} from './ui/Dialog';
import {TextInput} from './ui/TextInput';

type AccountDialogProps = {loginId: string; onLogOut: () => void; onClose: () => void};

/** 自分のアカウント：パスワードの変更と、ログアウト。 */
export function AccountDialog({loginId, onLogOut, onClose}: AccountDialogProps) {
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [note, setNote] = useState('');
  const [failed, setFailed] = useState(false);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    changePassword({current, new_password: next}).then(
      () => {
        setCurrent('');
        setNext('');
        setFailed(false);
        setNote('パスワードを変えました。');
      },
      (reason: unknown) => {
        setFailed(true);
        setNote(reason instanceof Error ? reason.message : '');
      },
    );
  };
  return (
    <Dialog title={`アカウント：${loginId}`} onClose={onClose}>
      <form className="dialog__form" onSubmit={submit}>
        <TextInput label="いまのパスワード" type="password" autoComplete="current-password" value={current} maxLength={200} onChange={event => setCurrent(event.target.value)} />
        <TextInput label="新しいパスワード（8 文字以上）" type="password" autoComplete="new-password" value={next} maxLength={200} onChange={event => setNext(event.target.value)} />
        {note !== '' && (
          <p className={failed ? 'message__error' : 'dialog__note'} role="status">
            {note}
          </p>
        )}
        <div className="dialog__actions">
          <Button type="submit" variant="primary" disabled={current === '' || next.length < 8}>
            パスワードを変える
          </Button>
          <Button onClick={onLogOut}>ログアウト</Button>
          <Button onClick={onClose}>閉じる</Button>
        </div>
      </form>
    </Dialog>
  );
}
