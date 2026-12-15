type UserMessageProps = {
  text: string;
  /** 押すと、この質問のときの論文を一覧に出す。論文が出なかった質問には渡さない。 */
  onPick?: () => void;
  /** いま、この質問のときの論文が一覧に出ている。 */
  shown: boolean;
};

/** 会話の側に出す、自分の発言 1 つ。 */
export function UserMessage({ text, onPick, shown }: UserMessageProps) {
  if (onPick === undefined)
    return <p className="message message--user">{text}</p>;
  return (
    <button
      type="button"
      className="message message--user message--pick"
      aria-pressed={shown}
      title="このときの論文を表示する"
      onClick={onPick}
    >
      {text}
    </button>
  );
}
