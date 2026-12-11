import {useState} from 'react';

/** 最初だけ出す案内（吹き出しなど）を、もう見たかどうか。見たことは、このブラウザに覚える。 */
export function useSeenOnce(name: string): {seen: boolean; markSeen: () => void} {
  const [seen, setSeen] = useState(() => {
    try {
      return window.localStorage.getItem(name) === '1';
    } catch {
      return false;
    }
  });
  const markSeen = () => {
    setSeen(true);
    try {
      window.localStorage.setItem(name, '1');
    } catch {
      // 覚えられなくても、この場では消える
    }
  };
  return {seen, markSeen};
}
