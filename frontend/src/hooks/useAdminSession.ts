import {useCallback, useEffect, useState} from 'react';
import {fetchMe, logIn, logOut, saveFont, setUp} from '../api/adminApi';
import type {AccountRequest, FontSize, MeResponse} from '../api/adminTypes';

const KEY_STORAGE = 'thesis-admin-key';
const KEY_LATER = 'thesis-admin-key-later';
const FONT_PX: Record<FontSize, number> = {標準: 16, 大: 18, 特大: 21};

/** 管理者のログインの状態、管理用のキー、文字の大きさ。キーは、このタブの間だけ覚える。 */
export function useAdminSession() {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [error, setError] = useState('');
  const [apiKey, setApiKey] = useState(() => sessionStorage.getItem(KEY_STORAGE) ?? '');
  const [later, setLater] = useState(() => sessionStorage.getItem(KEY_LATER) === '1');
  const [askingKey, setAskingKey] = useState(false);

  const reload = useCallback(async () => {
    try {
      setMe(await fetchMe());
      setError('');
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : '読み込めませんでした。');
    }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => void reload(), 0);
    return () => clearTimeout(timer);
  }, [reload]);

  // 管理画面の間だけ、文字の大きさを変える（学生画面に戻ったら、元に戻す）
  const font = me?.font ?? '大';
  useEffect(() => {
    document.documentElement.style.fontSize = `${FONT_PX[font]}px`;
    return () => {
      document.documentElement.style.fontSize = '';
    };
  }, [font]);

  const enter = async (account: AccountRequest) => {
    try {
      await (me?.setup_needed ? setUp(account) : logIn(account));
      await reload();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'ログインできませんでした。');
    }
  };
  const leave = async () => {
    // ログアウトしたら、管理用のキーも忘れる（F-A05）
    sessionStorage.removeItem(KEY_STORAGE);
    sessionStorage.removeItem(KEY_LATER);
    setApiKey('');
    setLater(false);
    await logOut().catch(() => undefined);
    await reload();
  };
  const saveKey = (value: string) => {
    sessionStorage.setItem(KEY_STORAGE, value);
    setApiKey(value);
    setAskingKey(false);
  };
  const skipKey = () => {
    sessionStorage.setItem(KEY_LATER, '1');
    setLater(true);
    setAskingKey(false);
  };
  const changeFont = async (next: FontSize) => {
    setMe(current => (current === null ? current : {...current, font: next}));
    await saveFont(next).catch(() => undefined);
  };

  return {
    me,
    error,
    apiKey,
    keyDialogOpen: me?.logged_in === true && (askingKey || (apiKey === '' && !later)),
    askKey: () => setAskingKey(true),
    enter: (account: AccountRequest) => void enter(account),
    leave: () => void leave(),
    saveKey,
    skipKey,
    changeFont: (next: FontSize) => void changeFont(next),
  };
}
