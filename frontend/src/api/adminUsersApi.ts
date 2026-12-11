import type {AdminUserRow, TemporaryPassword} from './accountTypes';
import {adminFetch, postJson} from './adminApi';

export const fetchUsers = () => adminFetch<AdminUserRow[]>('users');
export const resetUserPassword = (id: string) => postJson<TemporaryPassword>(`users/${id}/reset`, {});
export const deleteUser = (id: string) => adminFetch<{ok: boolean}>(`users/${id}`, {method: 'DELETE'});
