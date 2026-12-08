import {useEffect, useRef} from 'react';
import type {EventKind, ThesisCard} from '../api/askTypes';
import type {ResultsView} from '../hooks/resultsView';
import {AnswerFooter} from './AnswerFooter';
import {ThesisCardView} from './ThesisCardView';

type ResultsPaneProps = {
  view: ResultsView;
  canChat: boolean;
  onEvent: (turnId: string, kind: EventKind, card?: ThesisCard, position?: number) => void;
};

/** 画面の右側。見つかった論文の一覧。 */
export function ResultsPane({view, canChat, onEvent}: ResultsPaneProps) {
  const pane = useRef<HTMLElement>(null);
  const shownId = view.kind === 'cards' ? view.item.id : '';
  useEffect(() => {
    pane.current?.scrollTo({top: 0});
  }, [shownId]);

  if (view.kind === 'empty') {
    return (
      <section ref={pane} className="results results--empty" aria-label="論文の一覧">
        <p className="results__hint">{view.hint}</p>
      </section>
    );
  }
  const {item} = view;
  return (
    <section ref={pane} className="results" aria-label="論文の一覧" aria-live="polite">
      <p className="results__source">{item.source}</p>
      <h2 className="results__heading">
        「{item.question}」に近い論文<span className="results__count">{item.cards.length}件</span>
      </h2>
      <ul className="results__list">
        {item.cards.map((card, index) => (
          <ThesisCardView
            key={card.thesis.id}
            card={card}
            canChat={canChat}
            onPaperAction={kind => onEvent(item.turnId, kind, card, index)}
          />
        ))}
      </ul>
      {item.done && <AnswerFooter detail={item.detail} onRate={kind => onEvent(item.turnId, kind)} />}
    </section>
  );
}
