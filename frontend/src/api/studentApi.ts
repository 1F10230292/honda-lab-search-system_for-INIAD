import type {AskEvent, AskRequest, ConfigResponse, EventRequest} from './askTypes';
import {createSseParser} from './sseParser';

const NETWORK_ERROR = 'サーバーにつながりませんでした。少し待って、もう一度お試しください。';

export async function fetchConfig(): Promise<ConfigResponse> {
  const response = await fetch('/api/config');
  if (!response.ok) throw new Error(NETWORK_ERROR);
  return (await response.json()) as ConfigResponse;
}

/** 質問を送り、届いたイベントを順に onEvent へ渡す。キーは、この通信のヘッダーにだけ載せる。 */
export async function ask(
  request: AskRequest,
  apiKey: string,
  onEvent: (event: AskEvent) => void,
): Promise<void> {
  const headers: Record<string, string> = {'Content-Type': 'application/json'};
  if (apiKey) headers['X-Api-Key'] = apiKey;
  let response: Response;
  try {
    response = await fetch('/api/ask', {method: 'POST', headers, body: JSON.stringify(request)});
  } catch {
    onEvent({type: 'error', message: NETWORK_ERROR});
    return;
  }
  if (!response.ok || response.body === null) {
    onEvent({type: 'error', message: NETWORK_ERROR});
    return;
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  const parse = createSseParser();
  for (;;) {
    const {done, value} = await reader.read();
    if (done) break;
    parse(value).forEach(onEvent);
  }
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
