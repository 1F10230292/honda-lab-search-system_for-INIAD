import type {
  ConversationDetail,
  ConversationSummary,
  PaperChatHistory,
  PaperChatSummary,
  PasswordChangeRequest,
  StudentAccountRequest,
  StudentMe,
} from './accountTypes';
import {NETWORK_ERROR} from './postSse';

/** 断られたときは、サーバーが返した理由（detail）を Error にして投げる。 */
async function call<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const init: RequestInit = {method};
  if (body !== undefined) {
    init.headers = {'Content-Type': 'application/json'};
    init.body = JSON.stringify(body);
  }
  let response: Response;
  try {
    response = await fetch(`/api/${path}`, init);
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

type Ok = {ok: boolean};
const paper = (thesisId: string) => `history/papers/${encodeURIComponent(thesisId)}`;
const talk = (id: string) => `history/${encodeURIComponent(id)}`;

export const fetchStudentMe = () => call<StudentMe>('account/me');
export const signUp = (account: StudentAccountRequest) => call<Ok>('account/signup', 'POST', account);
export const logInStudent = (account: StudentAccountRequest) => call<Ok>('account/login', 'POST', account);
export const logOutStudent = () => call<Ok>('account/logout', 'POST', {});
export const changePassword = (request: PasswordChangeRequest) => call<Ok>('account/password', 'POST', request);

export const fetchConversations = () => call<ConversationSummary[]>('history');
export const fetchConversation = (id: string) => call<ConversationDetail>(talk(id));
export const deleteConversation = (id: string) => call<Ok>(talk(id), 'DELETE');
export const deleteAllHistory = () => call<Ok>('history', 'DELETE');
export const fetchPaperChats = () => call<PaperChatSummary[]>('history/papers');
export const fetchPaperChat = (thesisId: string) => call<PaperChatHistory>(paper(thesisId));
export const deletePaperChat = (thesisId: string) => call<Ok>(paper(thesisId), 'DELETE');
