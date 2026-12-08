import {useEffect, useState} from 'react';
import {fetchPaperInfo, pageImageUrl, type PaperInfo} from '../api/paperApi';

export const PAGES_PER_SCREEN = 8;

/** 論文を 8 ページずつ見るための状態。次の 8 ページは、先に読み込んでおく。 */
export function usePaperPages(thesisId: string) {
  const [info, setInfo] = useState<PaperInfo | null>(null);
  const [error, setError] = useState('');
  const [first, setFirst] = useState(1);

  useEffect(() => {
    let active = true;
    fetchPaperInfo(thesisId).then(
      loaded => active && setInfo(loaded),
      (reason: unknown) => active && setError(reason instanceof Error ? reason.message : '読み込めませんでした。'),
    );
    return () => {
      active = false;
    };
  }, [thesisId]);

  const total = info?.pages ?? 0;
  const last = Math.min(first + PAGES_PER_SCREEN - 1, total);
  const pages = Array.from({length: Math.max(last - first + 1, 0)}, (_, index) => first + index);

  useEffect(() => {
    // 「次の 8 ページ」を押したときに待たせないよう、先に画像を取りに行く
    const nextLast = Math.min(last + PAGES_PER_SCREEN, total);
    for (let page = last + 1; page <= nextLast; page += 1) new Image().src = pageImageUrl(thesisId, page);
  }, [thesisId, last, total]);

  return {
    info,
    error,
    pages,
    first,
    last,
    hasPrevious: first > 1,
    hasNext: last < total,
    previous: () => setFirst(Math.max(1, first - PAGES_PER_SCREEN)),
    next: () => setFirst(first + PAGES_PER_SCREEN),
  };
}
