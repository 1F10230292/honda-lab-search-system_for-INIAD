import {expect, test} from 'vitest';
import {splitAnswer} from './answerParts';

test('印のところで分け、結び付いていない印は消す', () => {
  const marks = {'[[図1]]': {kind: 'figure' as const, number: 0}};
  expect(splitAnswer('構成は図のとおり。\n[[図1]]\n[[図77]]\n以上です。', marks)).toEqual([
    {kind: 'text', text: '構成は図のとおり。'},
    {kind: 'image', label: '図1', mark: {kind: 'figure', number: 0}},
    {kind: 'text', text: '以上です。'},
  ]);
});

test('印が無ければ、文章 1 つ', () => {
  expect(splitAnswer('分かりません。', {})).toEqual([{kind: 'text', text: '分かりません。'}]);
});
