import type {AccountRequest, FontSize, MeResponse} from './adminTypes';
import {NETWORK_ERROR} from './postSse';

/** 管理用の入口を呼ぶ。断られたときは、サーバーが返した理由（detail）を Error にして投げる。 */
export async function adminFetch<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api/admin/${path}`, init);
  } catch {
    throw new Error(NETWORK_ERROR);
  }
  if (!response.ok) throw new Error(await detailOf(response));
  return (await response.json()) as T;
}

async function detailOf(response: Response): Promise<string> {
  try {
    const data = (await response.json()) as {detail?: unknown};
    return typeof data.detail === 'string' ? data.detail : NETWORK_ERROR;
  } catch {
    return NETWORK_ERROR;
  }
}

export function postJson<T>(path: string, body: unknown, apiKey = ''): Promise<T> {
  const headers: Record<string, string> = {'Content-Type': 'application/json'};
  // AI を使う処理のときだけ、管理用のキーを載せる
  if (apiKey) headers['X-Api-Key'] = apiKey;
  return adminFetch<T>(path, {method: 'POST', headers, body: JSON.stringify(body)});
}

export const fetchMe = () => adminFetch<MeResponse>('me');
export const setUp = (account: AccountRequest) => postJson<{ok: boolean}>('setup', account);
export const logIn = (account: AccountRequest) => postJson<{ok: boolean}>('login', account);
export const logOut = () => postJson<{ok: boolean}>('logout', {});
export const saveFont = (font: FontSize) => postJson<{ok: boolean}>('settings/font', {font});
