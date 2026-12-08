import {useState, type FormEvent} from 'react';
import type {AccountRequest} from '../../api/adminTypes';
import {Button} from '../ui/Button';
import {Card} from '../ui/Card';
import {TextInput} from '../ui/TextInput';

type AccountFormProps = {
  /** 最初の設定（ID とパスワードを決める）か、ふつうのログインか。 */
  mode: 'setup' | 'login';
  error: string;
  onSubmit: (account: AccountRequest) => void;
};

export function AccountForm({mode, error, onSubmit}: AccountFormProps) {
  const [adminId, setAdminId] = useState('');
  const [password, setPassword] = useState('');
  const [again, setAgain] = useState('');
  const isSetup = mode === 'setup';
  const mismatch = isSetup && again !== '' && again !== password;
  const ready = adminId.trim() !== '' && password !== '' && (!isSetup || again === password);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (ready) onSubmit({admin_id: adminId.trim(), password});
  };
  return (
    <Card className="admin-login">
      <h2 className="admin-login__title">{isSetup ? '管理者 ID とパスワードを決める' : '管理者ログイン'}</h2>
      {isSetup && <p className="admin-login__text">パスワードは 8 文字以上にしてください。</p>}
      <form className="dialog__form" onSubmit={submit}>
        <TextInput
          label="管理者 ID"
          autoComplete="username"
          value={adminId}
          maxLength={50}
          onChange={event => setAdminId(event.target.value)}
        />
        <TextInput
          label="パスワード"
          type="password"
          autoComplete={isSetup ? 'new-password' : 'current-password'}
          value={password}
          maxLength={200}
          onChange={event => setPassword(event.target.value)}
        />
        {isSetup && (
          <TextInput
            label="パスワード（もう一度）"
            type="password"
            autoComplete="new-password"
            value={again}
            maxLength={200}
            onChange={event => setAgain(event.target.value)}
          />
        )}
        {mismatch && <p className="message__error">2 つのパスワードが違います。</p>}
        {error !== '' && (
          <p className="message__error" role="alert">
            {error}
          </p>
        )}
        <div className="dialog__actions">
          <Button type="submit" variant="primary" disabled={!ready}>
            {isSetup ? '決める' : 'ログイン'}
          </Button>
        </div>
      </form>
    </Card>
  );
}
