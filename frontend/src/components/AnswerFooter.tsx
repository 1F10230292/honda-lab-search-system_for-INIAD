import {ThumbsDown, ThumbsUp} from 'lucide-react';
import {useState} from 'react';
import type {SearchDetail} from '../api/askTypes';
import {Button} from './ui/Button';

type AnswerFooterProps = {
  detail: SearchDetail | null;
  onRate: (rating: 'good' | 'bad') => void;
};

/** 回答の下に出す、評価のボタンと、畳んである検索の詳細。 */
export function AnswerFooter({detail, onRate}: AnswerFooterProps) {
  const [rating, setRating] = useState<'good' | 'bad' | null>(null);
  const rate = (value: 'good' | 'bad') => {
    setRating(value);
    onRate(value);
  };
  return (
    <div className="answer-footer">
      <div className="answer-footer__rating" role="group" aria-label="この回答の評価">
        <Button aria-pressed={rating === 'good'} onClick={() => rate('good')}>
          <ThumbsUp size={16} aria-hidden /> 良い
        </Button>
        <Button aria-pressed={rating === 'bad'} onClick={() => rate('bad')}>
          <ThumbsDown size={16} aria-hidden /> 良くない
        </Button>
      </div>
      {detail !== null && (
        <details className="answer-footer__detail">
          <summary>検索の詳細</summary>
          <dl>
            <dt>検索語</dt>
            <dd>{detail.queries.length > 0 ? detail.queries.join(' ／ ') : '（なし）'}</dd>
            <dt>件数</dt>
            <dd>{detail.hit_count} 件</dd>
            <dt>かかった時間</dt>
            <dd>{detail.seconds} 秒</dd>
          </dl>
        </details>
      )}
    </div>
  );
}
