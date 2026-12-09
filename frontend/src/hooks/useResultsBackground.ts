import {useEffect, useState} from 'react';

/** 論文の一覧の背景。どちらが見やすいかを試すための切り替え（選んだ色は、このブラウザに覚える）。 */
export type ResultsBackground = 'grey' | 'blue';

const STORAGE_KEY = 'results-background';

function remembered(): ResultsBackground {
  try {
    return window.localStorage.getItem(STORAGE_KEY) === 'blue' ? 'blue' : 'grey';
  } catch {
    return 'grey';
  }
}

export function useResultsBackground(): {background: ResultsBackground; toggle: () => void} {
  const [background, setBackground] = useState<ResultsBackground>(remembered);

  useEffect(() => {
    // 色そのものは tokens.css にある。ここでは、どちらを使うかの目印だけを付ける
    document.documentElement.dataset.resultsBg = background;
    try {
      window.localStorage.setItem(STORAGE_KEY, background);
    } catch {
      // 覚えられなくても、切り替えは使える
    }
  }, [background]);

  return {background, toggle: () => setBackground(now => (now === 'grey' ? 'blue' : 'grey'))};
}
