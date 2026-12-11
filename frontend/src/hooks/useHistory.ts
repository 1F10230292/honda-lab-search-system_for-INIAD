import {useCallback, useEffect, useState} from 'react';
import {deleteAllHistory, deleteConversation, deletePaperChat, fetchConversations, fetchPaperChats} from '../api/accountApi';
import type {ConversationSummary, PaperChatSummary} from '../api/accountTypes';

/** 履歴の窓の中身：検索の会話と、論文との会話の一覧。 */
export function useHistory() {
  const [conversations, setConversations] = useState<ConversationSummary[] | null>(null);
  const [paperChats, setPaperChats] = useState<PaperChatSummary[]>([]);
  const [error, setError] = useState('');

  const reload = useCallback(() => {
    Promise.all([fetchConversations(), fetchPaperChats()]).then(
      ([talks, papers]) => {
        setConversations(talks);
        setPaperChats(papers);
        setError('');
      },
      (reason: unknown) => setError(reason instanceof Error ? reason.message : ''),
    );
  }, []);
  useEffect(reload, [reload]);

  const after = (work: Promise<unknown>) => void work.then(reload, reload);
  return {
    conversations,
    paperChats,
    error,
    removeConversation: (id: string) => after(deleteConversation(id)),
    removePaperChat: (thesisId: string) => after(deletePaperChat(thesisId)),
    removeAll: () => after(deleteAllHistory()),
  };
}
