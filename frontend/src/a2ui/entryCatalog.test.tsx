import {A2uiSurface} from '@a2ui/react';
import {MessageProcessor, type ActionPayload} from '@a2ui/web_core';
import {act, cleanup, fireEvent, render, screen} from '@testing-library/react';
import {afterEach, expect, test} from 'vitest';
import contract from '../../../contract/entry_messages.json';
import {entryCatalog} from './entryCatalog';

afterEach(cleanup);

// サーバーが実際に作るメッセージ（contract/entry_messages.json）を、そのまま読ませる
function renderSurface(messages: unknown[], surfaceId: string) {
  const actions: ActionPayload[] = [];
  const processor = new MessageProcessor([entryCatalog], action => {
    actions.push(action);
  });
  processor.processMessages(messages as Parameters<typeof processor.processMessages>[0]);
  const surface = processor.model.surfacesMap.get(surfaceId);
  if (surface === undefined) throw new Error('surface が作られていない');
  render(<A2uiSurface surface={surface} />);
  return {actions, processor};
}

test('フォーム：空欄では送れず、入力すると検索語つきで送られる', () => {
  const {actions} = renderSurface(contract.form, 'form-contract-0001');
  const button = screen.getByRole('button', {name: '検索する'});
  expect(button).toHaveProperty('disabled', true);
  fireEvent.change(screen.getByLabelText('どのようなことを検索したいか'), {target: {value: '画像認識'}});
  fireEvent.click(screen.getByRole('button', {name: '検索する'}));
  expect(actions).toHaveLength(1);
  expect(actions[0]?.name).toBe('submit_search');
  expect(actions[0]?.context).toEqual({query: '画像認識'});
});

test('分野ボタン：押すと分野名が送られ、使用済みにすると押せなくなる', () => {
  const {actions, processor} = renderSurface(contract.fields, 'fields-contract-0001');
  fireEvent.click(screen.getByRole('button', {name: '医療（4 件）'}));
  expect(actions[0]?.name).toBe('select_field');
  expect(actions[0]?.context).toEqual({field: '医療'});
  act(() => {
    processor.processMessages(
      contract.fields_used as Parameters<typeof processor.processMessages>[0],
    );
  });
  expect(screen.getByRole('button', {name: '農業（2 件）'})).toHaveProperty('disabled', true);
  expect(screen.getByRole('button', {name: '医療（4 件）'}).getAttribute('aria-pressed')).toBe('true');
});

test('カタログに無い部品は表示しない', () => {
  const message = {
    version: '1.0' as const,
    createSurface: {
      surfaceId: 'x',
      catalogId: entryCatalog.id,
      components: [{id: 'root', component: 'Image', url: 'http://example.com/a.png'}],
    },
  };
  let container: HTMLElement | null = null;
  try {
    const processor = new MessageProcessor([entryCatalog]);
    processor.processMessages(message);
    const surface = processor.model.surfacesMap.get('x');
    if (surface !== undefined) container = render(<A2uiSurface surface={surface} />).container;
  } catch {
    // 受け取りの時点で断られても、表示の時点で断られても、どちらでもよい
    container = null;
  }
  expect(container?.querySelector('img') ?? null).toBeNull();
  expect(container?.textContent ?? '').not.toContain('example.com');
});
