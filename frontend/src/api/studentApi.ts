import type {AskEvent, AskRequest, ConfigResponse, EventRequest} from './askTypes';
import {NETWORK_ERROR, postSse, type KeyChoice} from './postSse';

export async function fetchConfig(): Promise<ConfigResponse> {
  const response = await fetch('/api/config');
  if (!response.ok) throw new Error(NETWORK_ERROR);
  return (await response.json()) as ConfigResponse;
}

const ASK_EVENTS = ['status', 'text', 'a2ui', 'cards', 'error', 'done'] as const;

/** 質問を送り、届いたイベントを順に onEvent へ渡す。 */
export function ask(request: AskRequest, key: KeyChoice, onEvent: (event: AskEvent) => void): Promise<void> {
  return postSse<AskEvent>('/api/ask', ASK_EVENTS, request, key, onEvent);
}

export async function sendEvent(request: EventRequest): Promise<void> {
  // 記録に失敗しても、利用者の操作は止めない
  try {
    await fetch('/api/event', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify(request),
    });
  } catch {
    return;
  }
}
