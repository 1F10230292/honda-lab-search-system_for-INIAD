import {expect, test} from 'vitest';
import {emptyAssistant, type ChatItem} from './conversationTypes';
import {pickResults} from './resultsView';

const card = {
  thesis: {
    id: 'T001',
    title: 't',
    summary: null,
    project: null,
    restricted: false,
    paper_url: null,
    folder_url: null,
    url_note: '',
  },
  headline: 'h',
  tags: [],
  has_paper: false,
};

test('フォームだけのときは、検索を促す', () => {
  const items: ChatItem[] = [{...emptyAssistant(), surfaceIds: ['form']}];
  expect(pickResults(items)).toEqual({kind: 'empty', hint: '検索内容を送ると、ここに論文が表示されます'});
});

test('分野ボタンが出ている間は、分野を選ぶよう促す', () => {
  const items: ChatItem[] = [
    {...emptyAssistant(), surfaceIds: ['form']},
    {...emptyAssistant(), surfaceIds: ['fields']},
  ];
  expect(pickResults(items)).toEqual({kind: 'empty', hint: '分野を選ぶと、ここに論文が表示されます'});
});

test('文章だけの回答が続いても、前に出した論文を出し続ける', () => {
  const shown = {...emptyAssistant(), cards: [card]};
  const items: ChatItem[] = [
    {...emptyAssistant(), surfaceIds: ['form']},
    shown,
    {...emptyAssistant(), texts: ['説明']},
  ];
  expect(pickResults(items)).toEqual({kind: 'cards', item: shown});
});
