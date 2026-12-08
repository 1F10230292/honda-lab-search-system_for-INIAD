import {adminFetch, postJson} from './adminApi';
import type {BuildKind, BuildStatus, TodoItem} from './buildTypes';

export const fetchBuild = () => adminFetch<BuildStatus>('build');
export const fetchTodo = () => adminFetch<TodoItem[]>('todo');
/** AI を使うので、管理用のキーを載せる。 */
export const startBuild = (kind: BuildKind, apiKey: string) =>
  postJson<BuildStatus>(`build/${kind}`, {}, apiKey);
