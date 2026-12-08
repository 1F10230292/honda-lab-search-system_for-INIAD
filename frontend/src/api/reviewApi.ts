import {adminFetch, postJson} from './adminApi';
import type {ReviewAction, ReviewList} from './reviewTypes';

export const fetchPending = () => adminFetch<ReviewList>('pending');
export const sendReview = (id: string, action: ReviewAction, note = '') =>
  postJson<{ok: boolean}>(`theses/${id}/review`, {action, note});
/** 要点の下書きを AI で作る。管理用のキーを載せる。 */
export const draftSummary = (id: string, apiKey: string) =>
  postJson<{ok: boolean}>(`theses/${id}/summarize`, {}, apiKey);
