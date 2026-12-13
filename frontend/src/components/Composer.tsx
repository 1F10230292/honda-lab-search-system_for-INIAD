import {ArrowRight} from 'lucide-react';
import {useState, type FormEvent, type KeyboardEvent} from 'react';
import {Button} from './ui/Button';

type ComposerProps = {
  disabled: boolean;
  placeholder: string;
  onSend: (text: string) => void;
};

/** 質問の入力欄。入力欄と送信ボタンを、1 つの枠にまとめる。Enter で送信、Shift + Enter で改行。 */
export function Composer({disabled, placeholder, onSend}: ComposerProps) {
  const [text, setText] = useState('');
  const send = () => {
    const trimmed = text.trim();
    if (trimmed === '' || disabled) return;
    onSend(trimmed);
    setText('');
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    send();
  };
  const onKeyDown = (event: KeyboardEvent<HTMLTextAreaElement>) => {
    // かな漢字変換を確定する Enter では、送らない
    if (event.key !== 'Enter' || event.shiftKey || event.nativeEvent.isComposing) return;
    event.preventDefault();
    send();
  };
  return (
    <form className="composer" onSubmit={submit}>
      <div className="composer__box">
        <textarea
          className="composer__text"
          aria-label="質問"
          rows={2}
          value={text}
          disabled={disabled}
          placeholder={placeholder}
          maxLength={500}
          onChange={event => setText(event.target.value)}
          onKeyDown={onKeyDown}
        />
        <Button
          type="submit"
          variant="primary"
          className="composer__send"
          aria-label="送信"
          disabled={disabled || text.trim() === ''}
        >
          <ArrowRight size={18} aria-hidden />
        </Button>
      </div>
      <p className="composer__hint">Enter で送信、Shift + Enter で改行</p>
    </form>
  );
}
