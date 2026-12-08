import {useCallback, useEffect, useRef, useState} from 'react';
import {applyMessages, createEntryBridge} from '../a2ui/entryProcessor';
import type {AskRequest, ClientAction} from '../api/askTypes';
import type {KeyChoice} from '../api/postSse';
import {ask} from '../api/studentApi';
import {applyEvent, replaceItem, toHistory} from './conversationReducer';
import {emptyAssistant, newId, type ChatItem} from './conversationTypes';

type RequestBody = Omit<AskRequest, 'conversation_id' | 'history'>;

export function useConversation(key: KeyChoice, ready: boolean) {
  const [conversationId, setConversationId] = useState(newId);
  const [items, setItems] = useState<ChatItem[]>([]);
  const [busy, setBusy] = useState(false);
  const itemsRef = useRef<ChatItem[]>([]);
  const [bridge] = useState(createEntryBridge);
  const processor = bridge.processor;

  const run = useCallback(
    async (body: RequestBody, userText: string, shown = true) => {
      setBusy(true);
      let answer = emptyAssistant();
      const history = toHistory(itemsRef.current);
      const added: ChatItem[] = userText ? [{id: newId(), role: 'user', text: userText, shown}, answer] : [answer];
      setItems(current => [...current, ...added]);
      await ask({...body, conversation_id: conversationId, history}, key, event => {
        const surfaceIds = event.type === 'a2ui' ? applyMessages(processor, event.messages) : [];
        answer = applyEvent(answer, event, surfaceIds);
        const snapshot = answer;
        setItems(current => replaceItem(current, snapshot));
      });
      setBusy(false);
    },
    [key, conversationId, processor],
  );

  // 部品が押されたときに呼ばれる関数と、送る履歴は、いつも最新のものを見るようにしておく
  useEffect(() => {
    itemsRef.current = items;
    bridge.setHandler((action: ClientAction) => {
      const shown = String(action.context.query ?? action.context.field ?? '');
      void run({kind: 'action', action}, shown, false);
    });
  }, [bridge, items, run]);

  // 会話の始まり（画面を開いたとき、リセットのあと）に、サーバーからフォームを受け取る。
  // すぐには送らず、1 拍おく（開発時に 2 回動いても、1 回目を取り消せるようにするため）
  useEffect(() => {
    if (!ready) return;
    const timer = setTimeout(() => void run({kind: 'start'}, ''), 0);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps -- 会話が変わったときだけ始め直す
  }, [conversationId, ready]);

  const sendMessage = (text: string) => void run({kind: 'message', message: text}, text);
  const reset = () => {
    setItems([]);
    setConversationId(newId());
  };

  return {conversationId, items, busy, processor, sendMessage, reset};
}
