import {useEffect, useRef, useState} from 'react';
import {pageImageUrl} from '../api/paperApi';
import type {Highlight} from '../api/paperChatTypes';
import type {PaperFocus} from '../hooks/paperFocus';
import {usePaperInfo} from '../hooks/usePaperInfo';

type PaperPagesProps = {
  thesisId: string;
  focus: PaperFocus | null;
};

const A4 = 210 / 297;

/** 論文の全ページを縦に並べ、AI が根拠にした場所にマーカーを重ねる。 */
export function PaperPages({thesisId, focus}: PaperPagesProps) {
  const paper = usePaperInfo(thesisId);
  const box = useRef<HTMLDivElement>(null);
  // 画像が届く前は A4 とみなして場所を取っておく（あとから高さが変わって、ずれないようにするため）
  const [ratios, setRatios] = useState<Record<number, number>>({});
  const total = paper.info?.pages ?? 0;
  const focusKey = focus?.key ?? '';

  useEffect(() => {
    if (focusKey === '' || total === 0) return;
    box.current?.querySelector('[data-focus="true"]')?.scrollIntoView({block: 'center'});
  }, [focusKey, total]);

  if (paper.error !== '') return <p role="alert">{paper.error}</p>;
  if (paper.info === null) return <p role="status">読み込んでいます…</p>;
  const focused = focus?.highlights[focus.index];
  return (
    <div ref={box} className="paper-pages">
      {Array.from({length: total}, (_, index) => index + 1).map(page => {
        const here = (focus?.highlights ?? []).filter(item => item.page === page);
        const whole = here.some(item => item.kind === 'page');
        return (
          <div
            key={page}
            className={whole ? 'paper-pages__page paper-pages__page--marked' : 'paper-pages__page'}
            style={{aspectRatio: ratios[page] ?? A4}}
            data-focus={focused?.page === page && focused.boxes.length === 0}
          >
            <img
              src={pageImageUrl(thesisId, page)}
              alt={`${page} ページ`}
              loading={page <= 2 ? 'eager' : 'lazy'}
              onLoad={event => {
                const {naturalWidth, naturalHeight} = event.currentTarget;
                if (naturalHeight > 0) setRatios(old => ({...old, [page]: naturalWidth / naturalHeight}));
              }}
            />
            {here.map((item, order) => (
              <Markers key={order} item={item} focused={item === focused} />
            ))}
            <span className="paper-pages__number">{page}</span>
          </div>
        );
      })}
    </div>
  );
}

function Markers({item, focused}: {item: Highlight; focused: boolean}) {
  return (
    <>
      {item.boxes.map(([left, top, right, bottom], index) => (
        <span
          key={index}
          className={`paper-marker paper-marker--${item.kind}`}
          data-focus={focused && index === 0}
          title={item.label}
          style={{
            left: `${left * 100}%`,
            top: `${top * 100}%`,
            width: `${(right - left) * 100}%`,
            height: `${(bottom - top) * 100}%`,
          }}
        />
      ))}
    </>
  );
}
