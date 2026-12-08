import {Send} from 'lucide-react';
import {useState, type FormEvent} from 'react';
import {Button} from './ui/Button';
import {TextInput} from './ui/TextInput';

type ComposerProps = {
  disabled: boolean;
  placeholder: string;
  onSend: (text: string) => void;
};

export function Composer({disabled, placeholder, onSend}: ComposerProps) {
  const [text, setText] = useState('');
  const submit = (event: FormEvent) => {
    event.preventDefault();
    const trimmed = text.trim();
    if (trimmed === '' || disabled) return;
    onSend(trimmed);
    setText('');
  };
  return (
    <form className="composer" onSubmit={submit}>
      <TextInput
        label="質問"
        hideLabel
        value={text}
        disabled={disabled}
        placeholder={placeholder}
        maxLength={500}
        onChange={event => setText(event.target.value)}
      />
      <Button type="submit" variant="primary" disabled={disabled || text.trim() === ''}>
        <Send size={16} aria-hidden /> 送る
      </Button>
    </form>
  );
}
