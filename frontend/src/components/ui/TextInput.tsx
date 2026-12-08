import {useId, type InputHTMLAttributes} from 'react';

type TextInputProps = InputHTMLAttributes<HTMLInputElement> & {
  label: string;
  /** 見た目ではラベルを出さず、読み上げにだけ伝えるとき。 */
  hideLabel?: boolean;
};

export function TextInput({label, hideLabel = false, id, ...rest}: TextInputProps) {
  const generatedId = useId();
  const inputId = id ?? generatedId;
  return (
    <div className="field">
      <label htmlFor={inputId} className={hideLabel ? 'visually-hidden' : 'field__label'}>
        {label}
      </label>
      <input id={inputId} className="field__input" {...rest} />
    </div>
  );
}
