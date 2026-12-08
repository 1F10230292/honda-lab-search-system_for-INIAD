import {adminFetch, postJson} from './adminApi';
import type {AdminThesis, DeleteResult, Overview, PaperSaved, ThesisEdit} from './adminDataTypes';

export const EXPORT_URL = '/api/admin/export.csv';

export const fetchOverview = () => adminFetch<Overview>('overview');
export const fetchTheses = () => adminFetch<AdminThesis[]>('theses');
export const fetchThesis = (id: string) => adminFetch<AdminThesis>(`theses/${id}`);
export const editThesis = (id: string, changes: ThesisEdit) =>
  postJson<AdminThesis>(`theses/${id}`, changes);
export const unpublishThesis = (id: string) =>
  postJson<{ok: boolean}>(`theses/${id}/unpublish`, {});
export const deleteTheses = (ids: string[]) => postJson<DeleteResult>('theses/delete', {ids});
export const deletePaper = (id: string) => postJson<{ok: boolean}>(`papers/${id}/delete`, {});
export const deleteOrphans = (ids: string[]) =>
  postJson<DeleteResult>('papers/orphans/delete', {ids});

/** 論文ファイル（PDF）を、そのまま本文として送る。 */
export const uploadPaper = (id: string, file: File) =>
  adminFetch<PaperSaved>(`papers/${id}`, {
    method: 'POST',
    headers: {'Content-Type': 'application/pdf'},
    body: file,
  });
