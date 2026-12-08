import {expect, test} from 'vitest';
import {createSseParser} from './sseParser';

test('イベントが途中で切れて届いても、そろってから取り出す', () => {
  const parse = createSseParser(['status', 'done']);
  expect(parse('event: status\ndata: {"type":"status","te')).toEqual([]);
  expect(parse('xt":"検索しています"}\n\nevent: done\ndata: {"type":"done","turn_id":"a","detail":null}\n\n')).toEqual([
    {type: 'status', text: '検索しています'},
    {type: 'done', turn_id: 'a', detail: null},
  ]);
});

test('知らない種類のイベントは捨てる', () => {
  const parse = createSseParser(['status', 'done']);
  expect(parse('event: other\ndata: {"type":"other"}\n\n')).toEqual([]);
});
