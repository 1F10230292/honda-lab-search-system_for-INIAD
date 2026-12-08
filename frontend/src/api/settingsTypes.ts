// 「設定」の入出力。backend/app/schemas/admin_settings.py と必ず一致させる。
import {adminFetch, postJson} from './adminApi';

export type StoragePaths = {
  database: string;
  papers: string;
  index: string;
  logs: string;
};

export type SettingsView = {
  model: string;
  default_model: string;
  admin_id: string;
  paths: StoragePaths;
};

export type ModelTestResult = {ok: boolean; text: string};

export type AccountChange = {
  current_password: string;
  admin_id: string;
  new_password: string;
};

type Ok = {ok: boolean};

export const fetchSettings = () => adminFetch<SettingsView>('settings');
export const fetchModels = (apiKey: string) =>
  adminFetch<string[]>('models', {headers: {'X-Api-Key': apiKey}});
export const testModel = (model: string, apiKey: string) =>
  postJson<ModelTestResult>('models/test', {model}, apiKey);
export const saveModel = (model: string) => postJson<Ok>('settings/model', {model});
export const changeAccount = (change: AccountChange) => postJson<Ok>('settings/account', change);
