import {A2uiSurface} from '@a2ui/react';
import type {EntryProcessor} from '../a2ui/entryProcessor';
import type {EventKind} from '../api/askTypes';
import type {AssistantItem} from '../hooks/conversationTypes';
import {AnswerFooter} from './AnswerFooter';
import {ThesisCardView} from './ThesisCardView';

type AssistantMessageProps = {
  item: AssistantItem;
  processor: EntryProcessor;
  onEvent: (kind: EventKind, thesisId?: string, position?: number) => void;
};

export function AssistantMessage({item, processor, onEvent}: AssistantMessageProps) {
  // 評価を付けられるのは、質問への答え（カードか文章）だけ。フォームや分野ボタンを出しただけの発言には付けない
  const isAnswer = item.cards.length > 0 || (item.texts.length > 0 && item.surfaceIds.length === 0);
  const answered = item.done && isAnswer;
  return (
    <div className="message message--assistant">
      {item.texts.map((text, index) => (
        <p key={index} className="message__text">
          {text}
        </p>
      ))}
      {item.surfaceIds.map(surfaceId => {
        const surface = processor.model.surfacesMap.get(surfaceId);
        return surface === undefined ? null : <A2uiSurface key={surfaceId} surface={surface} />;
      })}
      {item.cards.map((card, index) => (
        <ThesisCardView
          key={card.thesis.id}
          card={card}
          onPaperAction={kind => onEvent(kind, card.thesis.id, index)}
        />
      ))}
      {item.status !== '' && (
        <p className="message__status" role="status">
          {item.status}…
        </p>
      )}
      {item.error !== '' && (
        <p className="message__error" role="alert">
          {item.error}
        </p>
      )}
      {answered && <AnswerFooter detail={item.detail} onRate={rating => onEvent(rating)} />}
    </div>
  );
}
