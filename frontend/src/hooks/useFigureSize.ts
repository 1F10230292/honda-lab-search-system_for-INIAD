import {useState} from 'react';

/** 比べる範囲（px）。どれにするか決まったら、この切り替えは外して、決めた値を CSS に書く。 */
export const FIGURE_SIZE_MIN = 300;
export const FIGURE_SIZE_MAX = 500;
export const FIGURE_SIZE_STEP = 10;

const STORAGE_KEY = 'thesis-chat-figure-size';
const DEFAULT_SIZE = 400;

function inRange(value: number): number {
  if (!Number.isFinite(value) || value < FIGURE_SIZE_MIN || value > FIGURE_SIZE_MAX) return DEFAULT_SIZE;
  return Math.round(value);
}

function savedSize(): number {
  try {
    return inRange(Number(window.localStorage.getItem(STORAGE_KEY)));
  } catch {
    return DEFAULT_SIZE;
  }
}

/** 会話だけのときの、画像の幅の上限。窓を開き直しても同じ値で比べられるよう、ブラウザに覚えさせる。 */
export function useFigureSize(): [number, (size: number) => void] {
  const [size, setSize] = useState<number>(savedSize);
  const choose = (next: number) => {
    const value = inRange(next);
    setSize(value);
    try {
      window.localStorage.setItem(STORAGE_KEY, String(value));
    } catch {
      // 覚えられなくても、この窓の中では切り替わる
    }
  };
  return [size, choose];
}
