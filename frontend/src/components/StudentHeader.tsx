import {ChevronDown, History, KeyRound, Lock, LogOut, Plus, Search, User} from 'lucide-react';
import {Button} from './ui/Button';
import {Menu} from './ui/Menu';

type StudentHeaderProps = {
  loginId: string;
  busy: boolean;
  onHistory: () => void;
  onNewChat: () => void;
  onEditKey: () => void;
  onAccount: () => void;
  onLogOut: () => void;
};

/** 学生画面のいちばん上の帯。キー・パスワード・ログアウトは、自分の ID のボタンから開くメニューにまとめる。 */
export function StudentHeader({loginId, busy, onHistory, onNewChat, onEditKey, onAccount, onLogOut}: StudentHeaderProps) {
  return (
    <header className="page__header">
      <h1 className="page__title">
        <span className="page__mark" aria-hidden>
          <Search size={18} />
        </span>
        本多ラボ・卒論検索
      </h1>
      <div className="page__tools">
        <Button className="page__tool" onClick={onHistory} disabled={busy}>
          <History size={18} aria-hidden /> 履歴
        </Button>
        <Button className="page__tool page__tool--outlined" onClick={onNewChat} disabled={busy}>
          <Plus size={18} aria-hidden /> 新しい相談
        </Button>
        <span className="page__divider" aria-hidden />
        <Menu
          note={`${loginId} でログイン中`}
          trigger={
            <Button className="page__tool page__tool--outlined page__tool--user" aria-label={`アカウントのメニュー：${loginId}`}>
              <User size={18} aria-hidden /> {loginId} <ChevronDown size={16} aria-hidden />
            </Button>
          }
          items={[
            {label: 'API キーを変更', icon: <KeyRound size={18} aria-hidden />, onSelect: onEditKey},
            {label: 'パスワードを変更', icon: <Lock size={18} aria-hidden />, onSelect: onAccount},
            {label: 'ログアウト', icon: <LogOut size={18} aria-hidden />, onSelect: onLogOut, separated: true},
          ]}
        />
      </div>
    </header>
  );
}
