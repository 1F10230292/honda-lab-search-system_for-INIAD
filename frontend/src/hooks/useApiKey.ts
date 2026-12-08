import {useMemo, useState} from 'react';
import type {KeyChoice} from '../api/postSse';

const STORAGE_KEY = 'thesis-api-key';
const KEYLESS = 'thesis-keyless';

/**
 * キーは、このタブを開いている間だけ覚える（sessionStorage）。サーバーには保存しない。
 * storedKeyAvailable は、サーバーを動かしている PC 自身で開いていて、その PC に保存したキーを使えるとき。
 */
export function useApiKey(storedKeyAvailable: boolean) {
  const [apiKey, setApiKey] = useState(() => sessionStorage.getItem(STORAGE_KEY) ?? '');
  const [keyless, setKeyless] = useState(() => sessionStorage.getItem(KEYLESS) === '1');
  const [editing, setEditing] = useState(false);

  const save = (value: string) => {
    sessionStorage.setItem(STORAGE_KEY, value);
    sessionStorage.removeItem(KEYLESS);
    setApiKey(value);
    setKeyless(false);
    setEditing(false);
  };
  const useWithoutKey = () => {
    sessionStorage.removeItem(STORAGE_KEY);
    sessionStorage.setItem(KEYLESS, '1');
    setApiKey('');
    setKeyless(true);
    setEditing(false);
  };

  const choice = useMemo<KeyChoice>(() => ({apiKey, keyless}), [apiKey, keyless]);
  const usesStored = storedKeyAvailable && apiKey === '' && !keyless;
  const decided = apiKey !== '' || keyless || usesStored;
  return {
    choice,
    /** AI を使えるか（自分のキーか、この PC に保存したキーがある）。 */
    hasAi: apiKey !== '' || usesStored,
    decided,
    dialogOpen: !decided || editing,
    edit: () => setEditing(true),
    save,
    useWithoutKey,
    cancel: () => setEditing(false),
  };
}
