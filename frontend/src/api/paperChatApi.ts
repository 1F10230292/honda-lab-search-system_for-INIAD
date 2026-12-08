import {pageImageUrl} from './paperApi';
import type {Mark, PaperChatEvent, PaperChatRequest} from './paperChatTypes';
import {postSse, type KeyChoice} from './postSse';

const CHAT_EVENTS = ['status', 'answer', 'error', 'done'] as const;

export function paperChat(
  request: PaperChatRequest,
  key: KeyChoice,
  onEvent: (event: PaperChatEvent) => void,
): Promise<void> {
  return postSse<PaperChatEvent>('/api/paper_chat', CHAT_EVENTS, request, key, onEvent);
}

export function markImageUrl(thesisId: string, mark: Mark): string {
  if (mark.kind === 'page') return pageImageUrl(thesisId, mark.number);
  return `/api/papers/${encodeURIComponent(thesisId)}/figures/${mark.number}`;
}
