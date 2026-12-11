import {useCallback, useEffect, useState} from 'react';
import {fetchTodo} from '../../api/buildApi';
import type {TodoItem, TodoTab} from '../../api/buildTypes';
import type {useAdminSession} from '../../hooks/useAdminSession';
import {Button} from '../ui/Button';
import {BuildTab} from './BuildTab';
import {DataTab} from './DataTab';
import {IntakeTab} from './intake/IntakeTab';
import {PendingTab} from './PendingTab';
import {SettingsTab} from './SettingsTab';
import {TodoList} from './TodoList';
import {UsageTab} from './UsageTab';
import {UsersTab} from './UsersTab';

/** 管理画面のタブ。中身は、できたものから足していく。 */
const TABS = [
  {id: 'intake', label: '卒論を登録'},
  {id: 'data', label: 'データ'},
  {id: 'build', label: '要点・索引'},
  {id: 'pending', label: '承認待ち'},
  {id: 'usage', label: '利用状況'},
  {id: 'users', label: '利用者'},
  {id: 'settings', label: '設定'},
] as const;
type TabId = (typeof TABS)[number]['id'];

function isTab(tab: TodoTab): tab is TodoTab & TabId {
  return TABS.some(item => item.id === tab);
}

type AdminHomeProps = {
  session: ReturnType<typeof useAdminSession>;
  font: '標準' | '大' | '特大';
};

/** ログインしたあとの管理画面：やること、タブ、その中身。 */
export function AdminHome({session, font}: AdminHomeProps) {
  const [tab, setTab] = useState<TabId>('data');
  const [todo, setTodo] = useState<TodoItem[] | null>(null);

  const reloadTodo = useCallback(() => {
    fetchTodo()
      .then(setTodo)
      .catch(() => undefined);
  }, []);
  // タブを切り替えるたびに、やることを読み直す（前のタブでの作業を反映するため）
  useEffect(() => {
    const timer = setTimeout(reloadTodo, 0);
    return () => clearTimeout(timer);
  }, [reloadTodo, tab]);

  return (
    <>
      <nav className="admin__tabs" aria-label="管理画面の切り替え">
        {TABS.map(item => (
          <Button key={item.id} aria-pressed={tab === item.id} onClick={() => setTab(item.id)}>
            {item.label}
          </Button>
        ))}
      </nav>
      <main className="admin__main">
        <TodoList items={todo} canOpen={isTab} onOpen={next => isTab(next) && setTab(next)} />
        {tab === 'intake' && <IntakeTab apiKey={session.apiKey} />}
        {tab === 'data' && <DataTab />}
        {tab === 'build' && (
          <BuildTab apiKey={session.apiKey} onAskKey={session.askKey} onChanged={reloadTodo} />
        )}
        {tab === 'pending' && <PendingTab apiKey={session.apiKey} onChanged={reloadTodo} />}
        {tab === 'usage' && <UsageTab />}
        {tab === 'users' && <UsersTab />}
        {tab === 'settings' && (
          <SettingsTab
            font={font}
            onFont={session.changeFont}
            apiKey={session.apiKey}
            onAskKey={session.askKey}
          />
        )}
      </main>
    </>
  );
}
