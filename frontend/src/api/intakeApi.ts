import {adminFetch, postJson} from './adminApi';
import type {
  BatchResult,
  Bucket,
  IntakeView,
  JobView,
  MatchView,
  Picks,
  RowEdit,
  StashedFile,
} from './intakeTypes';

/** ファイルの中身を、そのまま本文として送る。名前は、照合のために別に送る（保存はされない）。 */
function postFile<T>(path: string, file: File, type: string): Promise<T> {
  const query = new URLSearchParams({name: file.name.slice(0, 300)});
  return adminFetch<T>(`${path}?${query.toString()}`, {
    method: 'POST',
    headers: {'Content-Type': type},
    body: file,
  });
}

export const fetchIntake = () => adminFetch<IntakeView>('intake');
export const sendCsv = (file: File) => postFile<IntakeView>('intake/csv', file, 'text/csv');
export const sendSimilar = (mark: string, same: boolean) =>
  postJson<IntakeView>('intake/similar', {mark, same});
export const sendEdits = (edits: RowEdit[]) => postJson<IntakeView>('intake/edits', {edits});
export const matchIntake = () => postJson<MatchView>('intake/match', {});
export const publishIntake = (picks: Picks, buildAfter: boolean, apiKey: string) =>
  postJson<JobView>('intake/publish', {picks, build_after: buildAfter}, apiKey);
export const resetIntake = () => postJson<{ok: boolean}>('intake/reset', {});

export const stashFile = (bucket: Bucket, file: File) =>
  postFile<StashedFile>(`stash/${bucket}`, file, 'application/pdf');
export const clearStash = (bucket: Bucket) => postJson<{ok: boolean}>(`stash/${bucket}/clear`, {});
export const matchBatch = () => postJson<MatchView>('papers-batch/match', {});
export const saveBatch = (picks: Picks) => postJson<BatchResult>('papers-batch/save', {picks});
