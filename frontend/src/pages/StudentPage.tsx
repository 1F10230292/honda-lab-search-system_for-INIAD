import {StudentHome} from '../components/StudentHome';
import {StudentLogin} from '../components/StudentLogin';
import {useStudentAccount} from '../hooks/useStudentAccount';

/** 学生画面。ログインしていなければ、入口だけを出す（F-S70）。 */
export function StudentPage() {
  const account = useStudentAccount();
  const {me} = account;
  if (me === null) {
    return <p className="admin-wait">{account.error !== '' ? account.error : '読み込んでいます…'}</p>;
  }
  if (!me.logged_in) return <StudentLogin error={account.error} onSubmit={account.enter} />;
  return <StudentHome loginId={me.login_id} onLogOut={account.leave} />;
}
