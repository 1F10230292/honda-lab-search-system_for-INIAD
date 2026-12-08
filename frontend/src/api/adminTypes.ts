// 管理画面の入出力。backend/app/schemas/admin_auth.py などと必ず一致させる。

export type FontSize = '標準' | '大' | '特大';

export type MeResponse = {
  setup_needed: boolean;
  can_setup: boolean;
  logged_in: boolean;
  admin_id: string;
  font: FontSize;
  shared: boolean;
};

export type AccountRequest = {
  admin_id: string;
  password: string;
};
