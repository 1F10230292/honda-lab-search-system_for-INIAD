import {useCallback, useEffect, useRef, useState} from 'react';
import type {KeyChoice} from '../api/postSse';
import {ask} from '../api/studentApi';
import {applyEvent, replaceItem, toHistory} from './conversationReducer';
import {emptyAssistant, newId, type ChatItem} from './conversationTypes';

export function useConversation(key: KeyChoice) {
  const [conversationId, setConversationId] = useState(newId);
  const [items, setItems] = useState<ChatItem[]>([]);
  const [busy, setBusy] = useState(false);
  // 送る履歴は、いつも最新のものを見るようにしておく
  const itemsRef = useRef<ChatItem[]>([]);
  useEffect(() => {
    itemsRef.current = items;
  }, [items]);

  const sendMessage = useCallback(
    async (text: string) => {
      setBusy(true);
      let answer = emptyAssistant();
      const history = toHistory(itemsRef.current);
      setItems(current => [...current, {id: newId(), role: 'user', text}, answer]);
      await ask({conversation_id: conversationId, message: text, history}, key, event => {
        answer = applyEvent(answer, event);
        const snapshot = answer;
        setItems(current => replaceItem(current, snapshot));
      });
      setBusy(false);
    },
    [key, conversationId],
  );

  const reset = () => {
    setItems([]);
    setConversationId(newId());
  };

  /** 履歴から選んだ会話を開く。続きの質問は、同じ会話に足される。 */
  const load = (id: string, saved: ChatItem[]) => {
    setItems(saved);
    setConversationId(id);
  };

  return {conversationId, items, busy, load, sendMessage: (text: string) => void sendMessage(text), reset};
}
