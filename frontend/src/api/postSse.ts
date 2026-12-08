import {createSseParser} from './sseParser';

export const NETWORK_ERROR = 'サーバーにつながりませんでした。少し待って、もう一度お試しください。';

type ErrorEvent = {type: 'error'; message: string};

/** キーの使い方。keyless は「キーなしで使う」を選んだとき（サーバーに保存したキーも使わせない）。 */
export type KeyChoice = {apiKey: string; keyless: boolean};

/**
 * JSON を送り、SSE で届いたイベントを順に onEvent へ渡す。キーは、この通信のヘッダーにだけ載せる。
 * types は、受け取るイベントの種類。つながらない・断られたときは、error のイベントを 1 つ渡して終わる。
 */
export async function postSse<TEvent>(
  url: string,
  types: readonly string[],
  body: unknown,
  key: KeyChoice,
  onEvent: (event: TEvent | ErrorEvent) => void,
): Promise<void> {
  const headers: Record<string, string> = {'Content-Type': 'application/json'};
  if (key.apiKey) headers['X-Api-Key'] = key.apiKey;
  if (key.keyless) headers['X-Keyless'] = '1';
  let response: Response;
  try {
    response = await fetch(url, {method: 'POST', headers, body: JSON.stringify(body)});
  } catch {
    onEvent({type: 'error', message: NETWORK_ERROR});
    return;
  }
  if (!response.ok || response.body === null) {
    onEvent({type: 'error', message: await refusal(response)});
    return;
  }
  const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
  const parse = createSseParser<TEvent>(types);
  for (;;) {
    const {done, value} = await reader.read();
    if (done) break;
    parse(value).forEach(onEvent);
  }
}

/** サーバーが断った理由（detail）が文で届いていれば、それを出す。 */
async function refusal(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as {detail?: unknown};
    return typeof data.detail === 'string' ? data.detail : NETWORK_ERROR;
  } catch {
    return NETWORK_ERROR;
  }
}
