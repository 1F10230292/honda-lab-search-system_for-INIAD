import {useState, type FormEvent} from 'react';
import type {StudentAccountRequest} from '../api/accountTypes';
import {Button} from './ui/Button';
import {Card} from './ui/Card';
import {TextInput} from './ui/TextInput';

type StudentLoginProps = {
  error: string;
  onSubmit: (mode: 'login' | 'signup', account: StudentAccountRequest) => void;
};

/** 学生画面の入口。ログインするか、ID とパスワードを自分で決めて作る（F-S70）。 */
export function StudentLogin({error, onSubmit}: StudentLoginProps) {
  const [mode, setMode] = useState<'login' | 'signup'>('login');
  const [loginId, setLoginId] = useState('');
  const [password, setPassword] = useState('');
  const [again, setAgain] = useState('');
  const isSignup = mode === 'signup';
  const mismatch = isSignup && again !== '' && again !== password;
  const ready = loginId.trim() !== '' && password !== '' && (!isSignup || again === password);
  const submit = (event: FormEvent) => {
    event.preventDefault();
    if (ready) onSubmit(mode, {login_id: loginId.trim(), password});
  };
  return (
    <div className="admin-gate">
      <h1 className="page__title">本多ラボ・卒論検索</h1>
      <Card className="admin-login">
        <h2 className="admin-login__title">{isSignup ? 'ID とパスワードを決める' : 'ログイン'}</h2>
        {isSignup && (
          <p className="admin-login__text">
            ID は半角の英数字で 3〜20 文字、パスワードは 8 文字以上。学籍番号や本名は ID
            に使わないでください。ほかのサービスと同じパスワードも避けてください。
          </p>
        )}
        <form className="dialog__form" onSubmit={submit}>
          <TextInput label="ID" autoComplete="username" value={loginId} maxLength={20} onChange={event => setLoginId(event.target.value)} />
          <TextInput
            label="パスワード"
            type="password"
            autoComplete={isSignup ? 'new-password' : 'current-password'}
            value={password}
            maxLength={200}
            onChange={event => setPassword(event.target.value)}
          />
          {isSignup && (
            <TextInput label="パスワード（もう一度）" type="password" autoComplete="new-password" value={again} maxLength={200} onChange={event => setAgain(event.target.value)} />
          )}
          {mismatch && <p className="message__error">2 つのパスワードが違います。</p>}
          {error !== '' && (
            <p className="message__error" role="alert">
              {error}
            </p>
          )}
          <div className="dialog__actions">
            <Button type="submit" variant="primary" disabled={!ready}>
              {isSignup ? '作って始める' : 'ログイン'}
            </Button>
            <Button variant="text" onClick={() => setMode(isSignup ? 'login' : 'signup')}>
              {isSignup ? 'ログインに戻る' : 'はじめての人は、ここから作る'}
            </Button>
          </div>
        </form>
        <p className="admin-login__text">パスワードを忘れたときは、管理者に伝えてください。</p>
      </Card>
    </div>
  );
}
