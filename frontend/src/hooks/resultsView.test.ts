import {expect, test} from 'vitest';
import {emptyAssistant, type ChatItem} from './conversationTypes';
import {pickResults, resultTargets} from './resultsView';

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

test('前の発言を選ぶと、そのときの論文を出す。選んだものが無ければ、いちばん新しいもの', () => {
  const first = {...emptyAssistant(), cards: [card], done: true};
  const second = {...emptyAssistant(), cards: [card], done: true};
  expect(pickResults([first, second], first.id)).toEqual({kind: 'cards', item: first});
  expect(pickResults([first, second], 'none')).toEqual({kind: 'cards', item: second});
});

test('質問は次の回答に結び付く。論文を出していない回答と、途中の回答は押せない', () => {
  const answer = {...emptyAssistant(), cards: [card], done: true};
  const textOnly = {...emptyAssistant(), texts: ['説明'], done: true};
  const running = {...emptyAssistant(), cards: [card]};
  const items: ChatItem[] = [
    {id: 'q1', role: 'user', text: 'a'},
    answer,
    {id: 'q2', role: 'user', text: 'b'},
    textOnly,
    {id: 'q3', role: 'user', text: 'c'},
    running,
  ];
  expect(resultTargets(items)).toEqual({q1: answer.id, [answer.id]: answer.id});
});
