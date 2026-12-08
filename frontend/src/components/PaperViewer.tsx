import {ChevronLeft, ChevronRight, X} from 'lucide-react';
import {useRef} from 'react';
import {pageImageUrl} from '../api/paperApi';
import {usePaperPages} from '../hooks/usePaperPages';
import {Button} from './ui/Button';
import {Dialog} from './ui/Dialog';

type PaperViewerProps = {
  thesisId: string;
  title: string;
  onClose: () => void;
};

export function PaperViewer({thesisId, title, onClose}: PaperViewerProps) {
  const paper = usePaperPages(thesisId);
  const top = useRef<HTMLDivElement>(null);
  const move = (step: () => void) => {
    step();
    top.current?.scrollIntoView();
  };
  const navigation = (
    <div className="viewer__nav">
      <Button className="viewer__move" disabled={!paper.hasPrevious} onClick={() => move(paper.previous)}>
        <ChevronLeft size={16} aria-hidden /> 前の 8 ページ
      </Button>
      <span aria-live="polite">
        {paper.first}〜{paper.last} ／ {paper.info?.pages ?? 0} ページ
      </span>
      <Button className="viewer__move" disabled={!paper.hasNext} onClick={() => move(paper.next)}>
        次の 8 ページ <ChevronRight size={16} aria-hidden />
      </Button>
    </div>
  );
  return (
    <Dialog title={title} className="dialog--wide" onClose={onClose}>
      <div ref={top} />
      <Button className="viewer__close" onClick={onClose}>
        <X size={16} aria-hidden /> 閉じる
      </Button>
      {paper.error !== '' && <p role="alert">{paper.error}</p>}
      {paper.info === null && paper.error === '' && <p role="status">読み込んでいます…</p>}
      {paper.info !== null && (
        <>
          {navigation}
          <div className="viewer__pages">
            {paper.pages.map(page => (
              <img
                key={page}
                className="viewer__page"
                src={pageImageUrl(thesisId, page)}
                alt={`${page} ページ`}
                loading={page === paper.first ? 'eager' : 'lazy'}
              />
            ))}
          </div>
          {navigation}
        </>
      )}
    </Dialog>
  );
}
