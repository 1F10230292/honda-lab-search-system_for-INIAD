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
  has_paper: false,
};

test('まだ論文を出していないときは、質問を促す', () => {
  const items: ChatItem[] = [{...emptyAssistant(), texts: ['該当なし']}];
  expect(pickResults(items)).toEqual({kind: 'empty', hint: '質問を送ると、ここに論文が表示されます'});
});

test('文章だけの回答が続いても、前に出した論文を出し続ける', () => {
  const shown = {...emptyAssistant(), cards: [card]};
  const items: ChatItem[] = [shown, {...emptyAssistant(), texts: ['説明']}];
  expect(pickResults(items)).toEqual({kind: 'cards', item: shown});
});
