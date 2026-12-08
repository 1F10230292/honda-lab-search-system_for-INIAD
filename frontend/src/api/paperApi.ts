// 論文ファイルの入出力。backend/app/schemas/paper.py と一致させる。

export type PaperInfo = {
  thesis_id: string;
  title: string;
  pages: number;
};

export async function fetchPaperInfo(thesisId: string): Promise<PaperInfo> {
  const response = await fetch(`/api/papers/${encodeURIComponent(thesisId)}`);
  if (!response.ok) throw new Error('この論文は表示できません。');
  return (await response.json()) as PaperInfo;
}

export function pageImageUrl(thesisId: string, page: number): string {
  return `/api/papers/${encodeURIComponent(thesisId)}/pages/${page}`;
}

export function downloadUrl(thesisId: string): string {
  return `/api/papers/${encodeURIComponent(thesisId)}/download`;
}
