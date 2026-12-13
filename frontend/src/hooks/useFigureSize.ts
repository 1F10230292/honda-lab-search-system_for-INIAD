import {useState} from 'react';

/** 比べる候補（px）。どれにするか決まったら、この切り替えは外して、決めた値を CSS に書く。 */
export const FIGURE_SIZES = [320, 340, 360, 380, 400, 420, 440, 460, 480, 500] as const;
export type FigureSize = (typeof FIGURE_SIZES)[number];

const STORAGE_KEY = 'thesis-chat-figure-size';
const DEFAULT_SIZE: FigureSize = 400;

function savedSize(): FigureSize {
  try {
    const value = Number(window.localStorage.getItem(STORAGE_KEY));
    return FIGURE_SIZES.find(size => size === value) ?? DEFAULT_SIZE;
  } catch {
    return DEFAULT_SIZE;
  }
}

/** 会話だけのときの、画像の幅の上限。窓を開き直しても同じ値で比べられるよう、ブラウザに覚えさせる。 */
export function useFigureSize(): [FigureSize, (size: FigureSize) => void] {
  const [size, setSize] = useState<FigureSize>(savedSize);
  const choose = (next: FigureSize) => {
    setSize(next);
    try {
      window.localStorage.setItem(STORAGE_KEY, String(next));
    } catch {
      // 覚えられなくても、この窓の中では切り替わる
    }
  };
  return [size, choose];
}
