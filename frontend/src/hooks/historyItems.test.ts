import {describe, expect, it} from 'vitest';
import {shortTime, toChatItems, toPaperLines} from './historyItems';

describe('履歴を画面の並びに戻す', () => {
  it('検索の 1 往復は、質問と回答の 2 つになる', () => {
    const items = toChatItems([
      {turn_id: 't1', question: '画像認識', texts: ['2 件です'], cards: [], heading: '画像認識', source: 'あなたの質問', error: ''},
    ]);
    expect(items.map(item => item.role)).toEqual(['user', 'assistant']);
    expect(items[1]).toMatchObject({done: true, turnId: 't1', question: '画像認識'});
  });

  it('論文との 1 往復は、質問と回答の 2 行になる', () => {
    const lines = toPaperLines([{question: '手法は？', answer: '答え', marks: {}, highlights: [], error: ''}]);
    expect(lines.map(line => line.text)).toEqual(['手法は？', '答え']);
  });

  it('時刻は、月日と時分だけにする', () => {
    expect(shortTime('2026-12-12 09:05:33')).toBe('12/12 09:05');
    expect(shortTime('不明')).toBe('不明');
  });
});
