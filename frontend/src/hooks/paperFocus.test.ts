import {expect, test} from 'vitest';
import type {Highlight} from '../api/paperChatTypes';
import {currentFocus} from './paperFocus';
import type {PaperChatLine} from './usePaperChat';

const mark = (label: string): Highlight => ({kind: 'page', label, page: 1, boxes: []});
const answer = (id: string, highlights: Highlight[]): PaperChatLine => ({
  id,
  role: 'assistant',
  text: 't',
  marks: {},
  highlights,
  status: '',
  error: '',
});

test('選んでいないときは、いちばん新しい回答の最初のマーカーを見せる', () => {
  const lines = [answer('a', [mark('p.1')]), answer('b', [mark('p.2'), mark('p.3')]), answer('c', [])];
  expect(currentFocus(lines, null)).toMatchObject({index: 0, highlights: [{label: 'p.2'}, {label: 'p.3'}]});
});

test('前の回答の場所を選ぶと、その回答のマーカーに戻る。選び直すたびに key が変わる', () => {
  const lines = [answer('a', [mark('p.1')]), answer('b', [mark('p.2')])];
  const first = currentFocus(lines, {lineId: 'a', index: 0, tick: 1});
  const again = currentFocus(lines, {lineId: 'a', index: 0, tick: 2});
  expect(first?.highlights[0]?.label).toBe('p.1');
  expect(first?.key).not.toBe(again?.key);
});

test('マーカーのある回答が無ければ、何も見せない', () => {
  expect(currentFocus([answer('a', [])], null)).toBeNull();
});
