import {A2uiSurface} from '@a2ui/react';
import type {EntryProcessor} from '../a2ui/entryProcessor';
import type {EventKind} from '../api/askTypes';
import type {AssistantItem} from '../hooks/conversationTypes';
import {AnswerFooter} from './AnswerFooter';

type AssistantMessageProps = {
  item: AssistantItem;
  processor: EntryProcessor;
  onRate: (kind: Extract<EventKind, 'good' | 'bad'>) => void;
};

/** 会話の側に出す、AI の発言 1 つ。論文の一覧は、ここではなく ResultsPane が出す。 */
export function AssistantMessage({item, processor, onRate}: AssistantMessageProps) {
  // 文章だけの回答（該当なし・説明など）には、ここで評価を付ける。論文を出した回答の評価は、一覧の下に付く
  const textOnly = item.cards.length === 0 && item.surfaceIds.length === 0 && item.texts.length > 0;
  return (
    <div className="message message--assistant">
      {item.texts.map((text, index) => (
        <p key={index} className="message__text">
          {text}
        </p>
      ))}
      {item.surfaceIds.map(surfaceId => {
        const surface = processor.model.surfacesMap.get(surfaceId);
        if (surface === undefined) return null;
        return (
          <div key={surfaceId} className="a2ui-block">
            <span className="a2ui-block__label">A2UI</span>
            <A2uiSurface surface={surface} />
          </div>
        );
      })}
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
      {item.done && textOnly && <AnswerFooter detail={item.detail} onRate={onRate} />}
    </div>
  );
}
