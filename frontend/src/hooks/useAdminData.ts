import {useCallback, useEffect, useState} from 'react';
import {fetchOverview, fetchTheses} from '../api/adminDataApi';
import type {AdminThesis, Overview} from '../api/adminDataTypes';

export function messageOf(reason: unknown): string {
  return reason instanceof Error ? reason.message : 'うまくいきませんでした。';
}

/** 「データ」の件数と卒論の一覧。操作のあとは reload で読み直す。 */
export function useAdminData() {
  const [overview, setOverview] = useState<Overview | null>(null);
  const [theses, setTheses] = useState<AdminThesis[]>([]);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');

  const reload = useCallback(async () => {
    try {
      const [nextOverview, nextTheses] = await Promise.all([fetchOverview(), fetchTheses()]);
      setOverview(nextOverview);
      setTheses(nextTheses);
      setError('');
    } catch (reason) {
      setError(messageOf(reason));
    }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => void reload(), 0);
    return () => clearTimeout(timer);
  }, [reload]);

  /** 操作を 1 つ行い、結果の知らせを出して、一覧を読み直す。 */
  const run = useCallback(
    async (work: () => Promise<string>) => {
      setNotice('');
      try {
        const done = await work();
        setError('');
        setNotice(done);
      } catch (reason) {
        setError(messageOf(reason));
      }
      await reload();
    },
    [reload],
  );

  return {overview, theses, error, notice, reload, run};
}
