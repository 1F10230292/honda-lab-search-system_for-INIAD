import {useCallback, useEffect, useState} from 'react';
import type {AdminUserRow} from '../../api/accountTypes';
import {deleteUser, fetchUsers, resetUserPassword} from '../../api/adminUsersApi';
import {shortTime} from '../../hooks/historyItems';
import {Button} from '../ui/Button';
import {Dialog} from '../ui/Dialog';
import {ConfirmDialog, type Confirmation} from './ConfirmDialog';

type Issued = {loginId: string; password: string};

/** 学生のアカウントの一覧（F-A80）。会話の中身は、管理者にも見せない。 */
export function UsersTab() {
  const [users, setUsers] = useState<AdminUserRow[] | null>(null);
  const [error, setError] = useState('');
  const [confirmation, setConfirmation] = useState<Confirmation | null>(null);
  const [issued, setIssued] = useState<Issued | null>(null);

  const fail = (reason: unknown) => setError(reason instanceof Error ? reason.message : '');
  const reload = useCallback(() => {
    fetchUsers().then(setUsers, fail);
  }, []);
  useEffect(reload, [reload]);

  const ask = (title: string, text: string, label: string, work: () => Promise<void>) =>
    setConfirmation({title, text, label, work: () => void work().then(() => setConfirmation(null), fail)});
  const reset = (user: AdminUserRow) =>
    ask('仮のパスワードを出す', `「${user.login_id}」のパスワードを作り直します。いまのパスワードは使えなくなります。`, '作り直す', async () => {
      const {password} = await resetUserPassword(user.id);
      setIssued({loginId: user.login_id, password});
    });
  const remove = (user: AdminUserRow) =>
    ask('利用者を削除する', `「${user.login_id}」と、その人の履歴をすべて消します。元に戻せません。`, '削除する', async () => {
      await deleteUser(user.id);
      reload();
    });

  if (users === null) return <p className="intake__text">{error !== '' ? error : '読み込んでいます…'}</p>;
  return (
    <section>
      <h2 className="admin__heading build__heading">利用者（{users.length} 人）</h2>
      <p className="intake__text">学生が自分で作った ID の一覧です。会話の中身は、ここでは見られません。</p>
      {error !== '' && <p className="message__error">{error}</p>}
      {users.length > 0 && (
        <div className="match">
          <table className="match__table">
            <thead>
              <tr>
                <th>ID</th>
                <th>作った日</th>
                <th>検索の会話</th>
                <th>操作</th>
              </tr>
            </thead>
            <tbody>
              {users.map(user => (
                <tr key={user.id}>
                  <td>{user.login_id}</td>
                  <td>{shortTime(user.created_at)}</td>
                  <td>{user.conversations}</td>
                  <td>
                    <Button variant="text" onClick={() => reset(user)}>
                      仮のパスワードを出す
                    </Button>
                    <Button variant="text" onClick={() => remove(user)}>
                      削除
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {confirmation !== null && <ConfirmDialog confirmation={confirmation} onCancel={() => setConfirmation(null)} />}
      {issued !== null && (
        <Dialog title={`「${issued.loginId}」の仮のパスワード`} onClose={() => setIssued(null)}>
          <p className="dialog__text">
            本人に伝えてください。この窓を閉じると、もう表示できません。本人は、ログインのあと「アカウント」から変えられます。
          </p>
          <p className="dialog__text">
            <code>{issued.password}</code>
          </p>
          <div className="dialog__actions">
            <Button onClick={() => setIssued(null)}>閉じる</Button>
          </div>
        </Dialog>
      )}
    </section>
  );
}
