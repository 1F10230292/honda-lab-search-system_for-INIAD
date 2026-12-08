import {useState} from 'react';
import type {FontSize} from '../api/adminTypes';
import {AccountForm} from '../components/admin/AccountForm';
import {AdminKeyDialog} from '../components/admin/AdminKeyDialog';
import {DataTab} from '../components/admin/DataTab';
import {IntakeTab} from '../components/admin/intake/IntakeTab';
import {Button} from '../components/ui/Button';
import {useAdminSession} from '../hooks/useAdminSession';

const FONTS: FontSize[] = ['標準', '大', '特大'];

/** 管理画面のタブ。中身は、できたものから足していく。 */
const TABS = [
  {id: 'intake', label: '卒論を登録'},
  {id: 'data', label: 'データ'},
  {id: 'settings', label: '設定'},
] as const;
type TabId = (typeof TABS)[number]['id'];

export function AdminPage() {
  const session = useAdminSession();
  const [tab, setTab] = useState<TabId>('data');
  const {me} = session;

  if (me === null) {
    return <p className="admin-wait">{session.error !== '' ? session.error : '読み込んでいます…'}</p>;
  }
  if (!me.logged_in) {
    return (
      <div className="admin-gate">
        <h1 className="page__title">ラボ論文検索　管理</h1>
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
        <h1 className="page__title">ラボ論文検索　管理</h1>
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
      <nav className="admin__tabs" aria-label="管理画面の切り替え">
        {TABS.map(item => (
          <Button key={item.id} aria-pressed={tab === item.id} onClick={() => setTab(item.id)}>
            {item.label}
          </Button>
        ))}
      </nav>
      <main className="admin__main">
        {tab === 'intake' && <IntakeTab apiKey={session.apiKey} />}
        {tab === 'data' && <DataTab />}
        {tab === 'settings' && (
          <section aria-label="文字の大きさ">
            <h2 className="admin__heading">文字の大きさ</h2>
            <div className="dialog__actions" role="group" aria-label="文字の大きさ">
              {FONTS.map(font => (
                <Button key={font} aria-pressed={me.font === font} onClick={() => session.changeFont(font)}>
                  {font}
                </Button>
              ))}
            </div>
          </section>
        )}
      </main>
      {session.keyDialogOpen && <AdminKeyDialog onSave={session.saveKey} onLater={session.skipKey} />}
    </div>
  );
}
