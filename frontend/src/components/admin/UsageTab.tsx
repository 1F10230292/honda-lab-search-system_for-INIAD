import {useCallback, useEffect, useState, type FormEvent} from 'react';
import {adminFetch, postJson} from '../../api/adminApi';
import type {UsageView} from '../../api/usageTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {TextInput} from '../ui/TextInput';
import {ConditionTable, RecentTable} from './UsageTables';

const RESEARCH_URL = '/api/admin/research.zip';

/** 管理画面の「利用状況」（F-A60〜F-A62）。 */
export function UsageTab() {
  const [view, setView] = useState<UsageView | null>(null);
  const [label, setLabel] = useState('');
  const [error, setError] = useState('');
  const [saved, setSaved] = useState(false);

  const reload = useCallback(async () => {
    try {
      const next = await adminFetch<UsageView>('usage');
      setView(next);
      setLabel(next.label);
    } catch (reason) {
      setError(messageOf(reason));
    }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => void reload(), 0);
    return () => clearTimeout(timer);
  }, [reload]);

  const saveLabel = async (event: FormEvent) => {
    event.preventDefault();
    setError('');
    try {
      await postJson<{ok: boolean}>('usage/label', {label});
      setSaved(true);
      await reload();
    } catch (reason) {
      setError(messageOf(reason));
    }
  };
  if (view === null) {
    return <p className="intake__text">{error !== '' ? error : '読み込んでいます…'}</p>;
  }
  const counts = [
    ['質問数', view.turns],
    ['使用トークン', view.tokens],
    ['エラー数', view.errors],
    ['AI と話す', view.paper_chats],
  ] as const;
  const modes = Object.entries(view.by_mode);
  return (
    <section aria-label="利用状況">
      {error !== '' && (
        <p className="message__error" role="alert">
          {error}
        </p>
      )}
      <dl className="counts">
        {counts.map(([name, count]) => (
          <div key={name} className="counts__item">
            <dt className="counts__label">{name}</dt>
            <dd className="counts__number">{count.toLocaleString()}</dd>
          </div>
        ))}
      </dl>
      {modes.length > 0 && (
        <p className="intake__text">
          方式別：{modes.map(([mode, count]) => `${mode} ${count} 件`).join('、')}
        </p>
      )}
      <h2 className="admin__heading build__heading">研究用データ</h2>
      <form className="usage__label" onSubmit={event => void saveLabel(event)}>
        <TextInput
          label="条件の名前（例：改善前／改善後）。これからの記録に付きます"
          value={label}
          maxLength={50}
          onChange={event => {
            setLabel(event.target.value);
            setSaved(false);
          }}
        />
        <Button type="submit">名前を付ける</Button>
        {saved && <span role="status">付けました。</span>}
      </form>
      <ConditionTable rows={view.conditions} />
      <p className="intake__text">
        <a className="data-tools__link" href={RESEARCH_URL} download>
          研究用データを zip で保存
        </a>
        （4 つの表と、列の説明）
      </p>
      <h2 className="admin__heading build__heading">該当なしだった質問</h2>
      {view.no_hit_questions.length === 0 ? (
        <p className="intake__text">ありません。</p>
      ) : (
        <ul className="usage__questions">
          {view.no_hit_questions.map(question => (
            <li key={question}>{question}</li>
          ))}
        </ul>
      )}
      <h2 className="admin__heading build__heading">最近の質問</h2>
      <RecentTable rows={view.recent} />
    </section>
  );
}
