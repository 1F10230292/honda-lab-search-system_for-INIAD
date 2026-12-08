import {useCallback, useEffect, useState} from 'react';
import {fetchBuild, startBuild} from '../../api/buildApi';
import type {BuildKind, BuildStatus, IndexState} from '../../api/buildTypes';
import {messageOf} from '../../hooks/useAdminData';
import {Button} from '../ui/Button';

const INDEX_TEXT: Record<IndexState, string> = {
  none: 'まだ作られていません。',
  stale: '古くなっています（作ったあとで、卒論が変わりました）。作り直してください。',
  fresh: '最新です。',
};

type BuildTabProps = {
  apiKey: string;
  onAskKey: () => void;
  /** 処理が終わったとき（「やること」を読み直すため）。 */
  onChanged: () => void;
};

/** 管理画面の「要点・索引」：要点をまとめて作る（F-A41）、索引を作る・作り直す（F-A42）。 */
export function BuildTab({apiKey, onAskKey, onChanged}: BuildTabProps) {
  const [status, setStatus] = useState<BuildStatus | null>(null);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    try {
      setStatus(await fetchBuild());
    } catch (reason) {
      setError(messageOf(reason));
    }
  }, []);
  useEffect(() => {
    const timer = setTimeout(() => void reload(), 0);
    return () => clearTimeout(timer);
  }, [reload]);

  // 動いている間は、進み具合を読み直す
  const running = status?.job != null && !status.job.finished;
  useEffect(() => {
    if (!running) return;
    const timer = setInterval(() => void reload(), 1000);
    return () => {
      clearInterval(timer);
      onChanged();
    };
  }, [running, reload, onChanged]);

  const start = async (kind: BuildKind) => {
    setError('');
    try {
      setStatus(await startBuild(kind, apiKey));
    } catch (reason) {
      setError(messageOf(reason));
    }
  };
  if (status === null) {
    return <p className="intake__text">{error !== '' ? error : '読み込んでいます…'}</p>;
  }
  const {job} = status;
  const created = status.index_created_at.slice(0, 16).replace('T', ' ');
  const blocked = running || apiKey === '';
  return (
    <section aria-label="要点・索引">
      {apiKey === '' && (
        <p className="admin__alert">
          AI を使うので、管理用の API キーが要ります。
          <Button variant="text" onClick={onAskKey}>
            キーを入れる
          </Button>
        </p>
      )}
      {error !== '' && (
        <p className="message__error" role="alert">
          {error}
        </p>
      )}
      <h2 className="admin__heading">要点（カードに出す 1〜2 文）</h2>
      <p className="intake__text">
        要点が無い卒論：{status.no_summary} 件。アブストラクトから、AI でまとめて作ります。
      </p>
      <Button disabled={blocked || status.no_summary === 0} onClick={() => void start('summaries')}>
        要点をまとめて作る
      </Button>
      <h2 className="admin__heading build__heading">索引（意味の近さで探すためのもの）</h2>
      <p className="intake__text">
        {INDEX_TEXT[status.index_state]}
        {status.index_state !== 'none' && `（${status.indexed} 件・${created}）`}
      </p>
      <Button disabled={blocked || status.approved === 0} onClick={() => void start('index')}>
        {status.index_state === 'none' ? '索引を作る' : '索引を作り直す'}
      </Button>
      {job !== null && (
        <p
          className={
            job.warn ? 'job__result job__result--warn build__job' : 'job__result build__job'
          }
          role="status"
        >
          {job.finished
            ? job.text
            : job.total > 0
              ? `作っています… ${job.done} / ${job.total}`
              : '作っています…'}
        </p>
      )}
    </section>
  );
}
