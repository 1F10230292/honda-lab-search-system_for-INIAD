import {useState} from 'react';

const STORAGE_KEY = 'thesis-api-key';
const KEYLESS = 'thesis-keyless';

/** キーは、このタブを開いている間だけ覚える（sessionStorage）。サーバーには保存しない。 */
export function useApiKey() {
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

  const decided = apiKey !== '' || keyless;
  return {apiKey, decided, dialogOpen: !decided || editing, edit: () => setEditing(true), save, useWithoutKey,
    cancel: () => setEditing(false)};
}
