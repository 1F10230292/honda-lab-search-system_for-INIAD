import type {HistoryTurn, PaperHistoryTurn} from '../api/accountTypes';
import {newId, type ChatItem} from './conversationTypes';
import type {PaperChatLine} from './usePaperChat';

/** 保存してあった検索の会話を、画面の発言の並びに戻す。 */
export function toChatItems(turns: HistoryTurn[]): ChatItem[] {
  return turns.flatMap<ChatItem>(turn => [
    {id: newId(), role: 'user', text: turn.question},
    {
      id: newId(),
      role: 'assistant',
      status: '',
      texts: turn.texts,
      cards: turn.cards,
      question: turn.heading,
      source: turn.source,
      error: turn.error,
      turnId: turn.turn_id,
      detail: null,
      done: true,
    },
  ]);
}

/** 保存してあった論文との会話を、画面の発言の並びに戻す。 */
export function toPaperLines(turns: PaperHistoryTurn[]): PaperChatLine[] {
  return turns.flatMap<PaperChatLine>(turn => [
    {id: newId(), role: 'user', text: turn.question},
    {
      id: newId(),
      role: 'assistant',
      text: turn.answer,
      marks: turn.marks,
      highlights: turn.highlights,
      status: '',
      error: turn.error,
    },
  ]);
}

/** 「2026-12-12 10:30:00」のような時刻を、月日と時分だけにする。 */
export function shortTime(text: string): string {
  const found = /^\d{4}-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})/.exec(text);
  return found === null ? text : `${Number(found[1])}/${Number(found[2])} ${found[3]}:${found[4]}`;
}
