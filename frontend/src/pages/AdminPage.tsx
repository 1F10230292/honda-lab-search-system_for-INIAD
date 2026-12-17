import {AccountForm} from '../components/admin/AccountForm';
import {AdminHome} from '../components/admin/AdminHome';
import {AdminKeyDialog} from '../components/admin/AdminKeyDialog';
import {Button} from '../components/ui/Button';
import {useAdminSession} from '../hooks/useAdminSession';

export function AdminPage() {
  const session = useAdminSession();
  const {me} = session;

  if (me === null) {
    return <p className="admin-wait">{session.error !== '' ? session.error : '読み込んでいます…'}</p>;
  }
  if (!me.logged_in) {
    return (
      <div className="admin-gate">
        <h1 className="page__title">本多ラボ・卒論検索　管理</h1>
        {me.setup_needed && !me.can_setup ? (
          <p className="message__error">
            管理者 ID とパスワードが、まだ決まっていません。サーバーを動かしている PC で、この画面を開いて決めてください。
          </p>
        ) : (
          <AccountForm mode={me.setup_needed ? 'setup' : 'login'} error={session.error} onSubmit={session.enter} />
        )}
      </div>
    );
  }
  return (
    <div className="admin">
      <header className="page__header">
        <h1 className="page__title">本多ラボ・卒論検索　管理</h1>
        <div className="page__tools">
          <Button variant="text" onClick={session.askKey}>
            {session.apiKey === '' ? '管理用キーを入れる' : '管理用キーを変更'}
          </Button>
          <Button variant="text" onClick={session.leave}>
            ログアウト
          </Button>
        </div>
      </header>
      {me.shared && (
        <p className="admin__notice">
          通信は暗号化していません。同じ無線 LAN の中だけで使ってください。
        </p>
      )}
      <AdminHome session={session} font={me.font} />
      {session.keyDialogOpen && <AdminKeyDialog onSave={session.saveKey} onLater={session.skipKey} />}
    </div>
  );
}
