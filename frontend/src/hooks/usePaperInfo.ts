import {useEffect, useState} from 'react';
import {fetchPaperInfo, type PaperInfo} from '../api/paperApi';

/** 論文のページ数などを取りに行く。 */
export function usePaperInfo(thesisId: string) {
  const [info, setInfo] = useState<PaperInfo | null>(null);
  const [error, setError] = useState('');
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
  return {info, error};
}
