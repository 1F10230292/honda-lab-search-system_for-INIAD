import {useState, type FormEvent} from 'react';
import {changeAccount} from '../../api/settingsTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {TextInput} from '../ui/TextInput';

type AccountSectionProps = {
  adminId: string;
  onSaved: () => Promise<void>;
};

/** 管理者 ID とパスワードの変更（F-A71）。 */
export function AccountSection({adminId, onSaved}: AccountSectionProps) {
  const [id, setId] = useState(adminId);
  const [current, setCurrent] = useState('');
  const [next, setNext] = useState('');
  const [again, setAgain] = useState('');
  const [note, setNote] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (next !== again) {
      setNote('新しいパスワードが、2 つの欄で違っています。');
      return;
    }
    setBusy(true);
    setNote('');
    try {
      await changeAccount({current_password: current, admin_id: id.trim(), new_password: next});
      setCurrent('');
      setNext('');
      setAgain('');
      await onSaved();
      setNote(next === '' ? '変更しました。' : '変更しました。ほかの場所のログインは切れました。');
    } catch (reason) {
      setNote(messageOf(reason));
    } finally {
      setBusy(false);
    }
  };
  return (
    <section aria-label="ID とパスワード">
      <h2 className="admin__heading build__heading">管理者 ID とパスワード</h2>
      <form className="settings__form" onSubmit={event => void submit(event)}>
        <TextInput
          label="管理者 ID"
          value={id}
          maxLength={50}
          required
          autoComplete="username"
          onChange={event => setId(event.target.value)}
        />
        <TextInput
          label="いまのパスワード"
          type="password"
          value={current}
          maxLength={200}
          required
          autoComplete="current-password"
          onChange={event => setCurrent(event.target.value)}
        />
        <TextInput
          label="新しいパスワード（変えないなら空のまま）"
          type="password"
          value={next}
          maxLength={200}
          autoComplete="new-password"
          onChange={event => setNext(event.target.value)}
        />
        <TextInput
          label="新しいパスワード（もう一度）"
          type="password"
          value={again}
          maxLength={200}
          autoComplete="new-password"
          onChange={event => setAgain(event.target.value)}
        />
        <div>
          <Button type="submit" variant="primary" disabled={busy}>
            変更する
          </Button>
        </div>
      </form>
      {note !== '' && (
        <p className="intake__text" role="status">
          {note}
        </p>
      )}
    </section>
  );
}
