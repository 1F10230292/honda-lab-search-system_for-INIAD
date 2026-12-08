import {useCallback, useEffect, useState} from 'react';
import type {FontSize} from '../../api/adminTypes';
import {fetchSettings, type SettingsView} from '../../api/settingsTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';
import {AccountSection} from './AccountSection';
import {ModelSection} from './ModelSection';

const FONTS: FontSize[] = ['標準', '大', '特大'];

type SettingsTabProps = {
  font: FontSize;
  onFont: (font: FontSize) => void;
  apiKey: string;
  onAskKey: () => void;
};

/** 管理画面の「設定」（F-A70〜F-A72）。 */
export function SettingsTab({font, onFont, apiKey, onAskKey}: SettingsTabProps) {
  const [view, setView] = useState<SettingsView | null>(null);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    try {
      setView(await fetchSettings());
    } catch (reason) {
      setError(messageOf(reason));
    }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => void reload(), 0);
    return () => clearTimeout(timer);
  }, [reload]);

  if (view === null) {
    return <p className="intake__text">{error !== '' ? error : '読み込んでいます…'}</p>;
  }
  const places = [
    ['卒論のデータ', view.paths.database],
    ['論文の PDF', view.paths.papers],
    ['索引', view.paths.index],
    ['利用の記録', view.paths.logs],
  ] as const;
  return (
    <div>
      <ModelSection view={view} apiKey={apiKey} onAskKey={onAskKey} onSaved={reload} />
      <AccountSection adminId={view.admin_id} onSaved={reload} />
      <section aria-label="保存場所">
        <h2 className="admin__heading build__heading">データの保存場所</h2>
        <p className="intake__text">バックアップは、この 4 つをコピーします。</p>
        <dl className="pending__body">
          {places.map(([name, path]) => (
            <div key={name}>
              <dt>{name}</dt>
              <dd className="pending__url">{path}</dd>
            </div>
          ))}
        </dl>
      </section>
      <section aria-label="文字の大きさ">
        <h2 className="admin__heading build__heading">文字の大きさ</h2>
        <div className="dialog__actions" role="group" aria-label="文字の大きさ">
          {FONTS.map(item => (
            <Button key={item} aria-pressed={font === item} onClick={() => onFont(item)}>
              {item}
            </Button>
          ))}
        </div>
      </section>
    </div>
  );
}
