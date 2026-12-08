import type {ReactCatalogComponent} from '@a2ui/react';
import {MessageProcessor, type ActionPayload} from '@a2ui/web_core';
import type {A2uiMessage, ClientAction} from '../api/askTypes';
import {entryCatalog} from './entryCatalog';

export type EntryProcessor = MessageProcessor<ReactCatalogComponent>;
type ProcessorInput = Parameters<EntryProcessor['processMessages']>[0];

export type EntryBridge = {
  processor: EntryProcessor;
  /** 押されたボタン・送られたフォームを受け取る関数を、入れ替える。 */
  setHandler: (handler: (action: ClientAction) => void) => void;
};

/** 入口の部品を出すための処理係を作る。受け取る関数は、あとから setHandler で渡す。 */
export function createEntryBridge(): EntryBridge {
  let current: (action: ClientAction) => void = () => undefined;
  const handle = (payload: ActionPayload) => {
    current({name: payload.name, surfaceId: payload.surfaceId, context: payload.context});
  };
  return {
    processor: new MessageProcessor<ReactCatalogComponent>([entryCatalog], handle),
    setHandler: handler => {
      current = handler;
    },
  };
}

/** サーバーから届いたメッセージを反映し、新しく作られた surface の id を返す。 */
export function applyMessages(processor: EntryProcessor, messages: A2uiMessage[]): string[] {
  processor.processMessages(messages as ProcessorInput);
  return messages
    .map(message => (message.createSurface as {surfaceId?: unknown} | undefined)?.surfaceId)
    .filter((id): id is string => typeof id === 'string');
}

/** 例の質問を選んだとき、フォームの入力欄に入れる（利用者が打ったのと同じ扱い）。 */
export function fillForm(processor: EntryProcessor, surfaceId: string, text: string): void {
  processor.model.surfacesMap.get(surfaceId)?.dataModel.set('/query', text);
}
