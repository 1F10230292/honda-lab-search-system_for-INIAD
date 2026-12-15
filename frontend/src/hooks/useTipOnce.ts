import {useState} from 'react';

/** 一度閉じた案内は、次からは出さない。ブラウザに覚えさせる（使えないときは、その場だけ閉じる）。 */
export function useTipOnce(storageKey: string): {open: boolean; close: () => void} {
  const [open, setOpen] = useState(() => {
    try {
      return window.localStorage.getItem(storageKey) === null;
    } catch {
      return true;
    }
  });
  const close = () => {
    setOpen(false);
    try {
      window.localStorage.setItem(storageKey, 'closed');
    } catch {
      // 覚えられなくても、閉じることはできる
    }
  };
  return {open, close};
}
